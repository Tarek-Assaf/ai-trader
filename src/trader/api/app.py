"""FastAPI application for health and operational status."""

from __future__ import annotations

import asyncio
import io
import json
import logging
import os
import random
import threading
import time
import traceback
from collections.abc import Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI

from trader.api.account_proxy import render_chart_for_accounts
from trader.api.account_proxy import router as account_command_router
from trader.api.control import router as control_router
from trader.api.health import (
    data_recorder_status,
    health_payload,
    set_runtime_health,
    set_runtime_status_provider,
    set_tai_demo_health_provider,
)
from trader.api.tradingview import router as tradingview_router
from trader.channels.knowledge import answer_knowledge
from trader.channels.router import ChatRouter, RoutedIntent
from trader.channels.telegram import NonceStore, TelegramBotTransport, TelegramChannel
from trader.core.accounts import DEFAULT_ACCOUNT_ID, current_account_id, load_accounts
from trader.core.audit import AuditEvent
from trader.core.config import load_all_configs
from trader.core.logging import configure_logging
from trader.core.settings import EnvironmentSettings
from trader.data.instruments import InstrumentMapper
from trader.data.recorder import CapitalDataRecorder, ParquetCandleStore
from trader.discovery.mission import MissionBoard, handle_command, state_dir
from trader.execution.control import ControlMode, build_account_controls
from trader.execution.reconciliation import capital_account_field_map_from_config
from trader.integrations.capital_com.client import CapitalComClient
from trader.integrations.capital_com.trading import CapitalComTradingClient
from trader.lab.runner import LabJobManager, LabRunner
from trader.reports.commands import CommandDataService
from trader.reports.entry_state import entry_state_lines
from trader.reports.trade_history import normalize_history_limit, trade_history_text
from trader.reports.trade_ledger import ClosedTradeSync, TradeLedger
from trader.reports.trade_retention import TradeRetentionStore
from trader.research.proposals import ProposalDecisionRecorder
from trader.runtime import (
    RuntimeComponents,
    RuntimeFeedAdapters,
    ScheduleCycleSource,
    build_default_factories,
    build_runtime,
    build_runtime_services,
    runtime_enabled,
)
from trader.runtime.factory import (
    RuntimeDependencyUnavailable,
    RuntimeFactories,
    build_runtime_components,
)
from trader.soak import SoakMonitor

_LOG = logging.getLogger(__name__)


def _runtime_failure_detail(exc: BaseException) -> str:
    """Return a short, secret-free diagnostic for a runtime startup failure.

    Dependency failures have fixed, secret-free messages that are useful to an
    operator. Arbitrary exceptions expose only their type and the innermost
    source location; exception values and messages must never enter health.
    """

    frames = traceback.extract_tb(exc.__traceback__)
    location = "unknown:unknown"
    if frames:
        frame = frames[-1]
        location = f"{Path(frame.filename).name}:{frame.name}"
    prefix = type(exc).__name__
    if isinstance(exc, RuntimeDependencyUnavailable):
        message = str(exc).strip()
        if message:
            return f"{prefix}: {message} ({location})"[:200]
    return f"{prefix} ({location})"[:200]


def _report_telegram_transport(state: Any, token: str) -> TelegramBotTransport:
    """Return the configured report transport, falling back safely.

    Runtime service construction can fail while the broker is rate limited.  In
    that path the optional transport is never assigned, but Telegram channel
    startup still needs a transport when the owner has configured Telegram.
    ``getattr`` keeps the degraded startup path alive without exposing the
    broker exception or any credentials.
    """
    configured = getattr(state, "report_telegram_transport", None)
    return configured or TelegramBotTransport(token, label=os.getenv("ACCOUNT_LABEL") or None)


def _telegram_polling_enabled() -> bool:
    """Return whether this process owns the Telegram polling loop.

    Worker accounts deliberately set ``TELEGRAM_POLLING=off`` so only account 01
    consumes updates.  They still need to flush alert messages themselves; otherwise
    ``TelegramChannel.send_alert`` only queues the message and no polling loop ever
    drains that queue.
    """
    return os.getenv("TELEGRAM_POLLING", "on").strip().lower() not in {
        "off",
        "no",
        "0",
        "false",
    }


def _send_tai_telegram_alert(
    app: Any, message: str, *, metadata: Mapping[str, object] | None = None
) -> None:
    """Deliver a Tai alert from either the main process or an account worker."""
    channel = getattr(app.state, "telegram_channel", None)
    send_alert = getattr(channel, "send_alert", None)
    if not callable(send_alert):
        return
    from trader.channels.telegram import Alert

    sent = send_alert(Alert(f"tai_demo:{time.time_ns()}", message[:900], metadata=metadata))
    # Account workers do not poll Telegram.  Flush their bounded alert queue immediately
    # so TP, SL, stop-to-entry and result notifications are delivered with the account label.
    # Do this off the trading thread: Telegram outages must never add network latency to
    # order submission or stop/target management.
    if sent and not _telegram_polling_enabled():
        flush = getattr(channel, "flush_with_retry", None)
        if not callable(flush):
            flush = getattr(channel, "flush", None)
        if callable(flush):
            threading.Thread(
                target=flush,
                name="telegram-worker-alert-flush",
                daemon=True,
            ).start()


def _extra_accounts(app_instance: FastAPI) -> dict[str, str]:
    """Extra accounts this process can steer: number -> name (empty inside a worker)."""
    controls = getattr(app_instance.state, "account_controls", None)
    if controls is None or current_account_id() != DEFAULT_ACCOUNT_ID:
        return {}
    from trader.runtime.account_workers import worker_accounts

    names = {account.number: account.name for account in worker_accounts(os.environ)}
    return {number: name for number, name in names.items() if controls.has(number)}


def _worker_status_lines(app_instance: FastAPI) -> list[str]:
    """Status of each extra account: its own full status, or its control state if it is silent."""
    names = _extra_accounts(app_instance)
    if not names:
        return []
    from trader.api.account_proxy import ask_worker

    lines: list[str] = []
    for number, name in names.items():
        answer = ask_worker(number, "/status")
        if answer is not None:
            lines += ["", f"Account {number} ({name}):", answer]
        else:
            # Do not read a restored pause snapshot while the worker API is
            # still booting.  That legacy row is not a live worker status and
            # made a normal startup look like broker_state_mismatch.
            lines += [
                "",
                f"Account {number} ({name}):",
                "Worker is starting/reconciling; entries status will appear when ready. "
                "Resume was not applied during startup.",
            ]
    return lines


def _command_renderer(
    command_handlers: dict[str, Any],
    workers: Callable[[], Mapping[str, str]] | None = None,
) -> Callable[[str, str], str]:
    """Render read-only Telegram commands through their data-service handlers.

    With extra accounts, ``/pnl 02`` asks account 02's worker, and ``/pnl`` shows every account.
    """
    if workers is not None:
        from trader.api.account_proxy import READ_ONLY_COMMANDS, render_for_accounts

        local = _command_renderer(command_handlers)

        def render_all(command: str, argument: str) -> str:
            if command not in READ_ONLY_COMMANDS:
                return local(command, argument)
            return render_for_accounts(command, argument, local=local, workers=workers)

        return render_all

    def render(command: str, argument: str) -> str:
        unavailable = f"{command[:32]} is unavailable right now."
        handler = command_handlers.get(command)
        if not callable(handler):
            return unavailable
        full_command = f"{command} {argument}".strip()
        try:
            value = handler(full_command)
        except Exception as exc:  # noqa: BLE001 - command failures stay bounded
            _LOG.warning(
                "telegram command handler failed command=%s (%s)",
                command[:32],
                type(exc).__name__,
            )
            return unavailable
        return value if isinstance(value, str) else unavailable

    return render


def _start_runtime_if_configured(
    app: FastAPI,
    settings: EnvironmentSettings,
    configs: dict[str, Any],
) -> None:
    """Start the core runtime only after an explicit complete composition.

    The application owns environment/config validation, while deployment code
    supplies ``app.state.runtime_components_factory`` once Redis, the database,
    PaperBroker, Guardian, OrderManager, reconciler, scheduler and settings
    service are constructed.  Refusing to invent partial components is a
    deliberate fail-safe: an eligible pod with missing dependencies stays
    stopped and keeps pause/kill controls available.
    """
    if not app.state.runtime_eligible:
        return
    control_source = app.state.execution_control_source
    factory = getattr(app.state, "runtime_components_factory", None)
    factories = getattr(app.state, "runtime_factories", None)
    if factory is None and not isinstance(factories, RuntimeFactories):
        try:
            factories = build_default_factories(
                settings,
                configs,
                services=getattr(app.state, "runtime_services", None),
            )
            app.state.runtime_factories = factories
        except Exception as exc:
            set_runtime_health("runtime_unavailable", _runtime_failure_detail(exc))
            _LOG.exception("runtime default composition unavailable")
    if factory is None and isinstance(factories, RuntimeFactories):

        def factory(current_settings: EnvironmentSettings, current_configs: dict[str, Any]) -> Any:
            return build_runtime_components(
                current_settings,
                current_configs,
                control_source,
                factories,
            )

    if not callable(factory) or control_source is None:
        _LOG.warning("runtime dependencies unavailable; core runtime remains stopped")
        return
    try:
        components = factory(settings, configs)
        if not isinstance(components, RuntimeComponents):
            raise TypeError("runtime component factory returned an invalid composition")
        if components.soak_monitor is None:
            components.soak_monitor = getattr(app.state, "soak_monitor", None)
        services = getattr(app.state, "runtime_services", None) or {}
        for name in ("pnl_guard", "position_manager", "log_scanner"):
            if getattr(components, name, None) is None and isinstance(services, dict):
                setattr(components, name, services.get(name))
        missing = components.missing_required()
        if missing:
            raise RuntimeError(f"runtime composition is incomplete: {', '.join(missing)}")
        schedule = configs.get("schedule")
        dump = getattr(schedule, "model_dump", None)
        schedule_values = dump() if callable(dump) else schedule
        cycle_source = (
            ScheduleCycleSource.from_config(schedule_values)
            if isinstance(schedule_values, dict)
            else None
        )
        if cycle_source is not None:
            # Recorder, session-calendar and news workers share this exact
            # source; adapters only enqueue stable trigger IDs and never trade.
            app.state.runtime_cycle_source = cycle_source
            app.state.runtime_feed_adapters = RuntimeFeedAdapters(
                cycle_source,
                alert=lambda message: _LOG.error("runtime feed alert: %s", message),
            )
            for source_name in ("recorder", "session_calendar", "news_calendar"):
                source = getattr(app.state, source_name, None)
                register = getattr(source, "register_feed_adapters", None)
                if callable(register):
                    register(app.state.runtime_feed_adapters)
        tai_runtime = _build_tai_demo_runtime(
            app,
            settings,
            configs,
            components,
            cycle_source,
            capital_client=getattr(app.state, "capital_client", None),
        )
        if tai_runtime is not None:
            metadata = dict(components.metadata)
            metadata["tai_demo_runtime"] = tai_runtime
            components.metadata = metadata
        runtime = build_runtime(
            components=components,
            control_source=control_source,
            alert=lambda message: _LOG.error("runtime alert: %s", message),
            cycle_source=cycle_source,
        )
        app.state.runtime = runtime
        set_runtime_status_provider(runtime.health_snapshot)
        # Lifespan is async, so the caller starts the service immediately after
        # this composition hook returns.
    except Exception as exc:
        app.state.runtime = None
        set_runtime_status_provider(None)
        set_runtime_health("runtime_unavailable", _runtime_failure_detail(exc))
        _LOG.exception("runtime composition unavailable")


def _build_tai_demo_runtime(
    app: FastAPI,
    settings: EnvironmentSettings,
    configs: dict[str, Any],
    components: RuntimeComponents,
    cycle_source: Any,
    *,
    capital_client: Any,
) -> Any:
    """Attach the opt-in Tai runner to the shared guarded cycle runtime."""
    previous_tai_runtime = getattr(app.state, "tai_demo_runtime", None)
    previous_state = (
        previous_tai_runtime.snapshot_state()
        if previous_tai_runtime is not None
        and callable(getattr(previous_tai_runtime, "snapshot_state", None))
        else None
    )
    app.state.tai_feed_tailer = None
    app.state.tai_feed_tailers = []
    set_tai_demo_health_provider(None)
    if not bool(getattr(settings, "tai_demo_experiment", False)):
        if not getattr(app.state, "tai_startup_logged", False):
            _LOG.info(
                "Tai demo startup experiment=off dry_run=%s epic=disabled warmup_bars=0 "
                "start_balance_present=%s",
                "on" if bool(getattr(settings, "tai_demo_dry_run", True)) else "off",
                "yes" if bool(str(getattr(settings, "tai_demo_start_balance", ""))) else "no",
            )
            app.state.tai_startup_logged = True
        return None
    if cycle_source is None or capital_client is None:
        raise RuntimeDependencyUnavailable(
            "Tai demo wiring requires cycle source and Capital client"
        )
    from trader.experiments.tai_feed import TaiLakeTailer
    from trader.experiments.tai_wiring import (
        CapitalBalanceProvider,
        CapitalInstrumentRulesProvider,
        TaiMarketSource,
        TaiRuntimeGroup,
        TaiSignalProvider,
        ThreeMinuteBarBuilder,
        build_tai_demo_runtime,
    )

    raw = configs.get("instruments")
    dump = getattr(raw, "model_dump", None)
    values = dump() if callable(dump) else raw
    instruments = values.get("instruments", values) if isinstance(values, dict) else {}
    configured: dict[str, str] = {}  # broker epic -> canonical symbol, in config order
    for symbol, item in instruments.items():
        if isinstance(item, dict) and item.get("capital_epic"):
            configured[str(item["capital_epic"])] = str(symbol)
    if not configured:
        configured = {"US100": "NAS100"}
    wanted = [part.strip() for part in os.getenv("TAI_DEMO_EPICS", "").split(",") if part.strip()]
    epics = [epic for epic in wanted if epic in configured] or [next(iter(configured))]
    first_epic = epics[0]
    workspace = Path(os.getenv("WORKSPACE_DIR", "/workspace"))
    lake_root = Path(os.getenv("DATA_LAKE_DIR", str(workspace / "data" / "lake")))
    ha_mode = str(getattr(settings, "tai_demo_ha_mode", "forming"))
    audit_writer = (getattr(app.state, "runtime_services", None) or {}).get("audit_writer")
    append_audit = getattr(audit_writer, "append", None)
    journal = _tai_audit_journal(append_audit)
    from trader.experiments.start_balance import StartBalanceStore
    from trader.reports.forward_bar_retention import ForwardBarRetentionShadow

    # One saved start balance per account workspace, shared by every market's runner.
    start_balances = StartBalanceStore(workspace / "state" / "tai_start_balance.json")

    def alert(message: str) -> None:
        _LOG.error("tai demo alert: %s", message)
        # One key per message: the limiter exists for flapping conditions, and a trade's
        # entry, partial exit and stop move can follow each other within seconds.  Worker
        # processes flush immediately because they intentionally do not poll Telegram.
        _send_tai_telegram_alert(app, message)

    guarded_manager = cast(
        Any,
        _guarded_order_manager(
            app,
            components.order_manager,
            _canonical_symbol_resolver(configs),
            settings=settings,
        ),
    )
    # The relaxed TradingView path still needs the two account-safety rules.  Keep
    # a broker-hours callback separate from the recorder/strategy context so a
    # stale or unavailable bar cannot block the safety-only check.
    app.state.tai_market_open_callbacks = {}
    market_sources: dict[str, Any] = {}
    adapters: dict[str, Any] = {}
    tailers: list[Any] = []
    shadow_books: dict[str, Any] = {}
    forward_retentions: dict[str, ForwardBarRetentionShadow] = {}
    market_hours_cache: dict[str, Any] = {}
    _tai_market_hours_prewarm(capital_client, epics, market_hours_cache)
    shadow_enabled = bool(getattr(settings, "t336_shadow_enabled", False))
    if shadow_enabled:
        from trader.data.market_hours import MarketHours
        from trader.experiments.t336_shadow import T336ShadowBook

    for epic in epics:
        previous_adapter = (
            previous_tai_runtime.adapters.get(epic)
            if isinstance(previous_tai_runtime, TaiRuntimeGroup)
            else (previous_tai_runtime if epic == first_epic else None)
        )
        previous_epic_state = (
            {k: v for k, v in previous_state.items() if getattr(v, "epic", epic) == epic}
            if previous_state is not None
            else None
        )
        previous_signal = (
            getattr(getattr(previous_adapter, "runner", None), "_signal", None)
            if previous_adapter is not None
            else None
        )
        signal = (
            previous_signal
            if isinstance(previous_signal, TaiSignalProvider) and previous_signal.ha_mode == ha_mode
            else TaiSignalProvider.from_lake(
                lake_root,
                epic,
                ha_mode=ha_mode,
                # TradingView decides entries externally; a bounded recent window is
                # enough for ATR/structure stops and avoids rescanning years of lake data.
                lookback_days=45
                if os.getenv("TAI_SIGNAL_SOURCE", "local").strip().lower() == "tradingview"
                else None,
            )
        )
        previous_builder = getattr(previous_adapter, "builder", None)
        builder = (
            previous_builder
            if isinstance(previous_builder, ThreeMinuteBarBuilder)
            else ThreeMinuteBarBuilder(epic)
        )
        pending_bars = (
            previous_adapter.pending_bars()
            if previous_adapter is not None
            and callable(getattr(previous_adapter, "pending_bars", None))
            else None
        )
        rules_provider = CapitalInstrumentRulesProvider(capital_client, epic)
        market_open = _tai_market_open(
            capital_client,
            epic,
            hours_cache=market_hours_cache,
        )
        app.state.tai_market_open_callbacks[epic.upper()] = market_open
        app.state.tai_market_open_callbacks[configured[epic].upper()] = market_open
        market_source = TaiMarketSource(rules_provider, signal, epic)
        market_sources[epic] = market_source
        market_sources[configured[epic].upper()] = market_source
        shadow_book = None
        if shadow_enabled:
            shadow_signal = TaiSignalProvider.from_lake(
                lake_root,
                epic,
                ha_mode=ha_mode,
                lookback_days=45
                if os.getenv("TAI_SIGNAL_SOURCE", "local").strip().lower() == "tradingview"
                else None,
            )
            market_hours = None
            try:
                market_hours = MarketHours.from_market_details(capital_client.market_details(epic))
            except (AttributeError, ValueError, TypeError):
                _LOG.warning("T-336 market-hours unavailable for %s", epic, exc_info=True)
            shadow_book = T336ShadowBook(
                epic=epic,
                output_dir=workspace / "state" / "t336_shadow",
                signal_provider=shadow_signal,
                size=Decimal(str(getattr(settings, "tai_demo_base_lot", "0.1"))),
                market_hours=market_hours,
            )
            shadow_books[epic] = shadow_book
        forward_retention = ForwardBarRetentionShadow(
            account_id=current_account_id(),
            emit=journal if callable(append_audit) else None,
        )
        forward_retentions[epic] = forward_retention
        adapter = build_tai_demo_runtime(
            settings,
            epic=epic,
            order_manager=guarded_manager,
            position_gateway=cast(Any, components.broker),
            control=app.state.execution_control_source,
            source=cycle_source,
            builder=builder,
            # Scope the balance lookup to this process' account.  Capital.com can
            # return more than one account from a valid session; without the
            # process account id the worker refuses the alert as ambiguous.
            balance_provider=CapitalBalanceProvider(capital_client, current_account_id()),
            rules_provider=rules_provider,
            signal_provider=signal,
            managed_state=previous_epic_state,
            pending_bars=pending_bars,
            journal=journal if callable(append_audit) else None,
            alert=alert,
            start_balance_store=start_balances,
            market_open=market_open,
            activity_provider=getattr(components.broker, "get_activity", None),
            shadow_book=shadow_book,
            forward_retention=forward_retention,
            state_path=workspace
            / "state"
            / (
                "tai_demo_positions.json"
                if epic == first_epic
                else f"tai_demo_positions_{epic}.json"
            ),
        )
        if adapter is None:
            return None
        adapters[epic] = adapter
        history = getattr(signal, "history", ())
        # Never replay recorded history as live bars: start after the warm-up, or
        # after the last closed minute when there is no warm-up at all.
        seed_after = (
            history[-1].at + timedelta(minutes=2)
            if history
            else datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=1)
        )
        tailers.append(
            TaiLakeTailer(
                lake_root,
                epic,
                adapter,
                market_open=market_open,
                seed_after=seed_after,
            )
        )
        if not getattr(app.state, "tai_startup_logged", False):
            _LOG.info(
                "Tai demo startup experiment=on dry_run=%s epic=%s warmup_bars=%d "
                "start_balance_present=%s warmup_last_bar=%s feed_seed_after=%s",
                "on" if bool(getattr(settings, "tai_demo_dry_run", True)) else "off",
                epic,
                getattr(signal, "warmup_bars", 0),
                "yes" if bool(str(getattr(settings, "tai_demo_start_balance", ""))) else "no",
                history[-1].at.isoformat() if history else "none",
                seed_after.isoformat(),
            )
    app.state.tai_startup_logged = True
    app.state.tai_market_source = market_sources[first_epic]
    app.state.tai_market_sources = market_sources
    runtime_adapter = TaiRuntimeGroup(adapters)
    if os.getenv("TAI_SIGNAL_SOURCE", "local").strip().lower() == "tradingview":
        for member in adapters.values():
            member.runner.external_signals_only = True
        _LOG.warning("TAI_SIGNAL_SOURCE=tradingview: entries follow the TradingView alerts")
    app.state.tai_demo_runtime = runtime_adapter
    app.state.t336_shadow_books = shadow_books
    app.state.t414_forward_retentions = forward_retentions
    set_tai_demo_health_provider(runtime_adapter.health_snapshot)
    app.state.tai_feed_tailers = tailers
    app.state.tai_feed_tailer = tailers[0]
    from trader.runtime.market_watch import DiskWatcher, MarketWatcher

    app.state.market_watcher = MarketWatcher(capital_client, epics, alert)
    app.state.closed_trade_sync = _closed_trade_sync(
        app,
        capital_client,
        alert,
        account_label=(os.getenv("ACCOUNT_LABEL", "01 Main Account").strip() or "01 Main Account"),
    )

    # The lab manager is created during lifespan, after this runtime assembly.
    # Resolve it at threshold time so the 90% disk guard still reaches the
    # manager that was created after the watcher.
    def pause_nonessential() -> None:
        manager = getattr(app.state, "lab_job_manager", None)
        callback = getattr(manager, "pause_nonessential", None)
        if callable(callback):
            callback()

    app.state.disk_watcher = DiskWatcher(
        alert,
        on_nonessential_pause=pause_nonessential,
    )
    return runtime_adapter


def _closed_trade_sync(
    app: FastAPI,
    capital_client: Any,
    alert: Any,
    *,
    account_label: str = "01 Main Account",
) -> Any:
    """Poller that stores Capital.com's closed-trade results and sends RESULT messages."""
    services = getattr(app.state, "runtime_services", None) or {}
    writer = services.get("audit_writer") if hasattr(services, "get") else None
    engine = getattr(writer, "engine", None)
    if engine is None or not callable(getattr(capital_client, "_request_trading", None)):
        return None
    return ClosedTradeSync(
        capital_client,
        TradeLedger(
            engine,
            writer,
            TradeRetentionStore(
                engine,
                account_id=current_account_id(),
                account_label=account_label,
            ),
        ),
        alert,
        account_label=account_label,
        alert_metadata=lambda message, metadata: _send_tai_telegram_alert(
            app, message, metadata=metadata
        ),
    )


def _tai_market_open(
    capital_client: Any,
    epic: str,
    *,
    hours_cache: dict[str, Any] | None = None,
) -> Callable[[datetime], bool]:
    """Broker opening hours for the stale-feed guard; unknown hours count as closed.

    ``hours_cache`` is injectable so the optional GOLD prewarm can share the
    parsed schedule with the callback. The default remains the original lazy
    per-epic cache, preserving fail-closed behavior.
    """
    from trader.data.market_hours import MarketHours

    key = epic.upper()
    state: dict[str, Any] = {"hours": (hours_cache or {}).get(key), "tried": None}

    def is_open(now: datetime) -> bool:
        hours = state["hours"]
        if hours is None:
            tried = state["tried"]
            if tried is not None and (now - tried) < timedelta(minutes=10):
                return False
            state["tried"] = now
            try:
                hours = MarketHours.from_market_details(capital_client.market_details(epic))
            except Exception:  # noqa: BLE001 - unknown hours must not raise stale alerts
                return False
            state["hours"] = hours
            if hours_cache is not None:
                hours_cache[key] = hours
        return bool(hours.is_open(now))

    return is_open


def _tai_market_hours_prewarm(
    capital_client: Any,
    epics: list[str],
    hours_cache: dict[str, Any],
) -> None:
    """Optionally prewarm GOLD broker hours without changing safety decisions.

    This lane is deliberately OFF unless ``TAI_GOLD_MARKET_HOURS_PREWARM`` is
    explicitly enabled. A failed prewarm is logged and left uncached; the normal
    callback then retries with its existing ten-minute throttle and still fails
    closed when broker hours are unavailable.
    """
    enabled = os.getenv("TAI_GOLD_MARKET_HOURS_PREWARM", "off").strip().lower()
    if enabled not in {"1", "true", "yes", "on"}:
        return
    from trader.data.market_hours import MarketHours

    for epic in epics:
        if epic.upper() not in {"GOLD", "XAUUSD"}:
            continue
        key = epic.upper()
        try:
            hours_cache[key] = MarketHours.from_market_details(capital_client.market_details(epic))
        except Exception:  # noqa: BLE001 - prewarm must never make startup fail
            _LOG.warning("Tai market-hours prewarm unavailable for %s", epic, exc_info=True)
            continue
        _LOG.info("Tai market-hours prewarm ready for %s", epic)


async def _tai_feed_loop(app: FastAPI) -> None:
    """Tail the recorder lake without coupling the API to the worker stream."""
    last_equity_sample = 0.0
    last_result_sync = 0.0
    while True:
        if time.monotonic() - last_equity_sample >= 60:
            last_equity_sample = time.monotonic()
            watcher = getattr(app.state, "market_watcher", None)
            if watcher is not None:
                try:
                    await asyncio.to_thread(watcher.poll)
                except Exception:  # noqa: BLE001 - never stop the feed
                    _LOG.warning("market watch failed", exc_info=True)
            disk = getattr(app.state, "disk_watcher", None)
            if disk is not None:
                try:
                    await asyncio.to_thread(disk.poll)
                except Exception:  # noqa: BLE001 - never stop the feed
                    _LOG.warning("disk watch failed", exc_info=True)
            if time.monotonic() - last_result_sync >= 120:
                last_result_sync = time.monotonic()
                results = getattr(app.state, "closed_trade_sync", None)
                if results is not None:
                    try:
                        await asyncio.to_thread(results.poll)
                    except Exception as exc:  # noqa: BLE001 - never stop the feed
                        status = getattr(exc, "status_code", None)
                        if status is None:
                            _LOG.warning("closed-trade sync failed", exc_info=True)
                        else:
                            # The broker said no: log its reason code on one line, not a trace.
                            _LOG.warning(
                                "closed-trade sync failed: broker HTTP %s code=%s retry_after=%s",
                                status,
                                getattr(exc, "error_code", None),
                                getattr(exc, "retry_after", None),
                            )
            tai_runtime = getattr(app.state, "tai_demo_runtime", None)
            adapters = getattr(tai_runtime, "adapters", None)
            runners = (
                [getattr(item, "runner", None) for item in adapters.values()]
                if isinstance(adapters, dict)
                else [getattr(tai_runtime, "runner", None)]
            )
            for runner in runners:
                check = getattr(runner, "check_broker_closed", None)
                if callable(check):
                    try:
                        await asyncio.to_thread(check)
                    except Exception:  # noqa: BLE001 - never stop the feed
                        _LOG.warning("broker closure check failed", exc_info=True)
            services = getattr(app.state, "runtime_services", None) or {}
            sampler = services.get("pnl_provider") if hasattr(services, "get") else None
            if callable(sampler):
                try:
                    await asyncio.to_thread(sampler)  # records one equity point
                except Exception:  # noqa: BLE001 - sampling must not stop the feed
                    _LOG.warning("equity sample failed", exc_info=True)
        tailers = getattr(app.state, "tai_feed_tailers", None) or []
        if tailers:
            for tailer in tuple(tailers):
                try:
                    await asyncio.to_thread(tailer.poll_once)
                except Exception:  # noqa: BLE001 - a lake read must not stop the API
                    _LOG.warning("Tai lake feed poll failed", exc_info=True)
            await asyncio.sleep(tailers[0].interval_seconds)
        else:
            await asyncio.sleep(1.0)


def _start_tai_feed_tailer(app: FastAPI) -> None:
    """Start one API-process tailer only when the gated runtime is composed."""
    tailers = getattr(app.state, "tai_feed_tailers", None)
    task = getattr(app.state, "tai_feed_task", None)
    if tailers and (task is None or task.done()):
        app.state.tai_feed_task = asyncio.create_task(_tai_feed_loop(app), name="tai-lake-feed")


class _MemoryUsageLedger:
    """Small process-local ledger used only when no database engine is available."""

    def __init__(self, *, daily_cap: Decimal, monthly_cap: Decimal) -> None:
        self.daily_cap = daily_cap
        self.monthly_cap = monthly_cap
        self.reserved = Decimal(0)
        self.records: list[dict[str, object]] = []

    def reserve(self, *, role: str, model: str, maximum_cost: Decimal) -> str:
        from uuid import uuid4

        maximum = Decimal(str(maximum_cost))
        if not role or not model or maximum <= 0 or not maximum.is_finite():
            raise ValueError("invalid LLM reservation")
        if self.reserved + maximum > self.monthly_cap or self.reserved + maximum > self.daily_cap:
            raise RuntimeError("configured LLM spend cap reached")
        reservation = str(uuid4())
        self.reserved += maximum
        self.records.append({"id": reservation, "role": role, "model": model, "reserved": maximum})
        return reservation

    def settle(
        self,
        reservation_id: str,
        *,
        input_tokens: int,
        output_tokens: int,
        cost_usd: Decimal,
        latency_ms: int,
        outcome: str,
    ) -> None:
        for record in self.records:
            if record["id"] == reservation_id:
                record.update(
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost_usd=cost_usd,
                    latency_ms=latency_ms,
                    outcome=outcome,
                )
                return
        raise RuntimeError("LLM reservation was not found")


class _MockIntentClient:
    """Deterministic no-network LLM path used by default on the pod."""

    async def complete(self, role: str, messages: tuple[Any, ...], schema: type[Any]) -> Any:
        del role, messages, schema
        return RoutedIntent(
            intent="unknown",
            confidence=0.0,
            clarifying_question="The mock assistant is enabled; use a supported command.",
            flags=("mock",),
        )


def _chart_png(_command: str, argument: str) -> bytes:
    """Render an empty, headless chart without querying a broker or database."""
    from trader.viz import equity_curve

    figure = equity_curve([], title=argument or "Trading chart")
    buffer = io.BytesIO()
    try:
        figure.savefig(buffer, format="png", dpi=120)
        return buffer.getvalue()
    finally:
        clear = getattr(figure, "clear", None)
        if callable(clear):
            clear()


def _build_chat_router(
    settings: EnvironmentSettings,
    configs: dict[str, Any],
    *,
    control_handler: Any,
    command_handlers: dict[str, Any],
    accounts: Callable[[], Mapping[str, str]] | None = None,
) -> ChatRouter:
    """Build a mock-by-default router; hosted LLM use is opt-in and budgeted."""
    provider_name = (settings.llm_provider or os.getenv("LLM_PROVIDER") or "mock").strip().lower()
    llm: Any = _MockIntentClient()
    if provider_name == "anthropic" and settings.anthropic_api_key is not None:
        try:
            from trader.agents.llm.client import LLMClient

            llm_config = configs["llm"].model_dump()
            budget = llm_config["budget"]
            monthly_cap = Decimal(str(budget["monthly_usd_cap"]))
            daily_cap = Decimal(str(budget["daily_usd_cap"]))
            if monthly_cap <= 0 or daily_cap <= 0:
                raise ValueError("LLM monthly cap must be positive")
            llm = LLMClient.from_environment(
                config=llm_config,
                ledger=_MemoryUsageLedger(daily_cap=daily_cap, monthly_cap=monthly_cap),
            )
        except Exception as exc:
            _LOG.warning(
                "Anthropic router unavailable (%s); using mock provider", type(exc).__name__
            )
    return ChatRouter(
        llm=llm,
        control_handler=control_handler,
        command_handlers=command_handlers,
        accounts=accounts,
        # The same read-only renderer as "/pnl 02": it only asks that account's worker.
        account_handler=(
            _command_renderer(command_handlers, accounts) if accounts is not None else None
        ),
        knowledge_handler=answer_knowledge,
    )


def _tai_audit_journal(
    append_audit: Callable[[Any], Any] | None,
) -> Callable[[Mapping[str, object]], None]:
    """Persist Tai decisions to the audit log; never let a storage error stop trading."""

    def journal(payload: Mapping[str, object]) -> None:
        if not callable(append_audit):
            return
        try:
            event_type = str(payload.get("event", "tai_demo"))
            plain = json.loads(json.dumps(dict(payload), default=str))
            append_audit(AuditEvent(event_type, plain))
        except Exception:  # noqa: BLE001 - audit storage must not break the strategy
            _LOG.warning("tai demo audit write failed", exc_info=True)

    return journal


def _canonical_symbol_resolver(configs: Mapping[str, Any]) -> Callable[[str], str]:
    """Map a broker epic or alias (US100) to its configured canonical symbol (NAS100)."""
    raw = configs.get("instruments")
    dump = getattr(raw, "model_dump", None)
    values = dump() if callable(dump) else raw
    instruments = values.get("instruments", values) if isinstance(values, dict) else {}
    names: dict[str, str] = {}
    for symbol, item in instruments.items():
        names[str(symbol).upper()] = str(symbol)
        if isinstance(item, dict):
            for alias in (item.get("capital_epic"), *(item.get("aliases") or ())):
                if alias:
                    names[str(alias).upper()] = str(symbol)
    return lambda epic: names.get(str(epic).upper(), str(epic))


def _guarded_order_manager(
    app: FastAPI,
    manager: Any,
    canonical: Callable[[str], str],
    *,
    settings: EnvironmentSettings,
) -> Any:
    """Route deterministic-strategy entries through the Risk Guardian first."""
    from trader.runtime.approval import (
        GuardedEntrySubmitter,
        RuntimeApproval,
        tradingview_skips_drawdown,
        tradingview_skips_limits,
    )

    approval = (getattr(app.state, "runtime_services", None) or {}).get("approval")
    if not isinstance(approval, RuntimeApproval):
        _LOG.warning("Guardian approval adapter unavailable; strategy entries stay unguarded")
        return manager
    bypass = bool(getattr(settings, "tai_demo_bypass_guardian", False))
    if bypass and (
        settings.broker_env != "demo"
        or settings.trading_mode != "paper"
        or settings.live_trading_enabled
    ):
        raise RuntimeDependencyUnavailable(
            "TAI demo Guardian bypass requires broker_env=demo, trading_mode=paper, "
            "and live trading disabled"
        )
    if bypass:
        _LOG.warning("Tai demo Guardian sizing bypass enabled for paper/demo only")
    skip_limits = tradingview_skips_limits(settings)
    if skip_limits:
        _LOG.warning("TradingView entries skip the risk-percent and loss limits (paper/demo only)")
    skip_drawdown = tradingview_skips_drawdown(settings)
    if skip_drawdown:
        _LOG.warning("TradingView entries skip the drawdown halt (paper/demo only, D-100)")
    return GuardedEntrySubmitter(
        approval,
        manager,
        canonical,
        bypass_guardian=bypass,
        bypass_relaxed=skip_limits,
        skip_drawdown_relaxed=skip_drawdown,
    )


def _capital_execution_enabled(settings: EnvironmentSettings) -> bool:
    """Real Capital.com DEMO orders need an explicit switch and the demo environment."""
    return (
        os.getenv("EXECUTION_BROKER", "paper").strip().lower() == "capital_demo"
        and settings.broker_env == "demo"
        and settings.trading_mode == "paper"
    )


def _capital_execution_broker(
    app: FastAPI, settings: EnvironmentSettings, capital_client: Any
) -> Any | None:
    """Build the demo broker used for real Capital.com orders, or None for the simulator."""
    if not _capital_execution_enabled(settings):
        return None
    from trader.execution.brokers.capital_runtime import CapitalRuntimeBroker
    from trader.integrations.capital_com.trading import CapitalComTradingClient

    fields = getattr(app.state, "capital_account_fields", None)
    mapper = getattr(app.state, "instrument_mapper", None)
    if not isinstance(capital_client, CapitalComTradingClient) or fields is None or mapper is None:
        _LOG.error("Capital.com demo execution requested but its dependencies are unavailable")
        raise RuntimeError("Capital.com demo execution dependencies are unavailable")
    _LOG.warning("EXECUTION_BROKER=capital_demo: orders go to the Capital.com DEMO account")
    return CapitalRuntimeBroker(
        capital_client,
        fields,
        contract_size=lambda epic: mapper.get(epic).contract_size,
        concurrent_leg_submission=(
            bool(getattr(settings, "execution_concurrent_leg_submission", False))
            and settings.broker_env == "demo"
            and settings.trading_mode == "paper"
            and not settings.live_trading_enabled
        ),
    )


def _lazy_market_source(app: FastAPI) -> Callable[[str], Any]:
    """Market snapshot for the Guardian, filled in once the Tai runtime exists."""

    def source(instrument: str) -> Any:
        from trader.runtime.context import ContextUnavailable

        sources = getattr(app.state, "tai_market_sources", None) or {}
        provider = sources.get(str(instrument).upper()) or getattr(
            app.state, "tai_market_source", None
        )
        if provider is None:
            raise ContextUnavailable("market snapshot source is not ready")
        return provider(instrument)

    return source


def _lazy_safety_market_source(app: FastAPI) -> Callable[[str], Any]:
    """Build the minimal broker-hours snapshot used by TradingView safety checks."""

    def source(instrument: str) -> Any:
        from trader.risk.guardian import MarketSnapshot
        from trader.runtime.context import ContextUnavailable

        callbacks = getattr(app.state, "tai_market_open_callbacks", None) or {}
        callback = callbacks.get(str(instrument).strip().upper())
        if callback is None:
            raise ContextUnavailable("broker market-hours source is not ready")
        now = datetime.now(UTC)
        try:
            opened = callback(now)
        except Exception as exc:  # noqa: BLE001 - unknown broker hours fail closed
            raise ContextUnavailable("broker market hours are unavailable") from exc
        if not isinstance(opened, bool):
            raise ContextUnavailable("broker market hours are unavailable")
        # Guardian's market-open rule only needs these fields.  Quotes/ATR are
        # deliberately neutral because safety_only never evaluates quote, spread,
        # stale-data, sizing, or recorder rules.
        return MarketSnapshot(
            latest_data_at=now,
            market_open=opened,
            in_break=False,
            bid=Decimal("1"),
            ask=Decimal("1"),
            atr=Decimal("1"),
        )

    return source


def _install_runtime_services(
    app: FastAPI,
    settings: EnvironmentSettings,
    configs: dict[str, Any],
    *,
    recorder: CapitalDataRecorder | None,
    capital_client: CapitalComClient | None,
    recorder_status_provider: Callable[[], Mapping[str, object] | None] | None = None,
) -> None:
    """Build and register the complete runtime service mapping."""
    app.state.runtime_services = build_runtime_services(
        settings,
        configs,
        overrides={
            "control_source": app.state.execution_control_source,
            "control_writer": app.state.execution_control_writer,
            "recorder": recorder,
            "recorder_status_provider": recorder_status_provider or data_recorder_status,
            "instrument_mapper": app.state.instrument_mapper,
            "market_details_client": capital_client,
            "market_context_source": _lazy_market_source(app),
            "safety_market_context_source": _lazy_safety_market_source(app),
            "soak_monitor": app.state.soak_monitor,
            **(
                {"broker": execution_broker}
                if (execution_broker := _capital_execution_broker(app, settings, capital_client))
                is not None
                else {}
            ),
            **(getattr(app.state, "runtime_service_overrides", None) or {}),
        },
    )
    for source_name in ("recorder", "session_calendar", "news_calendar"):
        setattr(app.state, source_name, app.state.runtime_services.get(source_name))
    services: Any = app.state.runtime_services
    scheduler = services.get("report_scheduler")

    def report_provider(period: str) -> Any:
        render = getattr(scheduler, "render", None)
        if not callable(render):
            render = getattr(scheduler, "run", None)
        if not callable(render):
            raise RuntimeError("report scheduler is unavailable")
        return render(period)

    app.state.command_data_service = CommandDataService(
        services.get("broker"),
        pnl_provider=services.get("pnl_provider"),
        risk_provider=services.get("risk_provider"),
        report_provider=report_provider,
        soak_provider=lambda: app.state.soak_monitor,
    )


async def _runtime_retry_loop(
    app: FastAPI,
    settings: EnvironmentSettings,
    configs: dict[str, Any],
    *,
    recorder: CapitalDataRecorder | None,
    capital_client: CapitalComClient | None,
    recorder_status_provider: Callable[[], Mapping[str, object] | None] | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    jitter: Callable[[float, float], float] = random.uniform,
) -> None:
    """Retry runtime composition in the background with bounded backoff."""
    attempt = 0
    while True:
        base_delay = min(30.0 * (2**attempt), 300.0)
        delay = base_delay + jitter(0.0, min(30.0, base_delay * 0.1))
        await sleep(delay)
        try:
            _install_runtime_services(
                app,
                settings,
                configs,
                recorder=recorder,
                capital_client=capital_client,
                recorder_status_provider=recorder_status_provider,
            )
            _start_runtime_if_configured(app, settings, configs)
            runtime = getattr(app.state, "runtime", None)
            if runtime is None:
                raise RuntimeError("runtime composition unavailable")
            await runtime.start()
            _start_tai_feed_tailer(app)
            set_runtime_health(None)
            return
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - keep API alive while retrying
            detail = _runtime_failure_detail(exc)
            set_runtime_health("runtime_unavailable", detail)
            _LOG.exception("runtime retry unavailable")
            attempt = min(attempt + 1, 4)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> Any:
    """Fail startup on invalid settings or config; register secret redaction."""
    settings = EnvironmentSettings()
    configure_logging(settings.sensitive_values())
    redis_url = settings.redis_url.get_secret_value() if settings.redis_url is not None else None
    if settings.role == "all":
        redis_url = redis_url or "redis://127.0.0.1:6379/0"
    _app.state.execution_control_source = None
    _app.state.execution_control_writer = None
    _app.state.telegram_channel = None
    _app.state.telegram_stop = None
    _app.state.telegram_thread = None
    _app.state.runtime = None
    set_runtime_status_provider(None)
    _app.state.runtime_cycle_source = None
    _app.state.runtime_feed_adapters = None
    _app.state.tai_feed_tailer = None
    _app.state.tai_feed_tailers = []
    _app.state.tai_feed_task = None
    _app.state.tai_demo_runtime = None
    set_tai_demo_health_provider(None)
    _app.state.tai_startup_logged = False
    _app.state.runtime_services = None
    _app.state.runtime_service_overrides = None
    set_runtime_health(None)
    # Runtime service assembly is best effort.  Always create this state slot
    # before the optional report scheduler wiring so a broker 429 cannot turn
    # into an AttributeError while the Telegram channel starts.
    _app.state.report_telegram_transport = None
    _app.state.command_data_service = None
    _app.state.lab_job_manager = None
    _app.state.soak_monitor = SoakMonitor(
        Path(os.getenv("SOAK_EVIDENCE_DIR", "/workspace/state/soak"))
    )
    _app.state.runtime_eligible = runtime_enabled(settings)
    if _app.state.runtime_eligible:
        # Runtime dependencies are composed only after the validated broker,
        # database and Redis services are available.  Keeping this explicit
        # state prevents a paper/demo startup from silently running a partial
        # decision loop that could bypass OrderManager.
        _LOG.info("Demo runtime composition is eligible; waiting for core dependencies")
    _app.state.account_controls = None
    _app.state.execution_control_all_writer = None
    if redis_url:
        try:
            # Each account obeys its own switch and the shared one.  The main process (account
            # 01) also holds every worker account's switch so Telegram can steer them.
            account_id = current_account_id()
            account_ids = [account_id]
            if account_id == DEFAULT_ACCOUNT_ID:
                account_ids += [
                    account.account_id
                    for account in load_accounts(os.environ).active
                    if account.account_id != DEFAULT_ACCOUNT_ID
                ]
            controls = build_account_controls(redis_url=redis_url, account_ids=account_ids)
            _app.state.account_controls = controls
            _app.state.execution_control_source = controls.source_for(account_id)
            _app.state.execution_control_writer = controls.account_writer(account_id)
            _app.state.execution_control_all_writer = controls.writer(None)
        except Exception as exc:
            _LOG.warning("Execution control unavailable (%s)", type(exc).__name__)
    default_dir = Path("/app/config") if Path("/app/config").is_dir() else Path("config")
    baked_ceilings = Path("/app/baked/risk_ceilings.yaml")
    if not baked_ceilings.is_file():
        baked_ceilings = default_dir / "risk_ceilings.yaml"
    volume_dir = Path("/workspace/config")
    configs = load_all_configs(
        default_dir,
        volume_config_dir=volume_dir if volume_dir.is_dir() else None,
        baked_ceilings_path=baked_ceilings,
    )
    _app.state.instrument_mapper = None
    _app.state.capital_account_fields = None
    _app.state.capital_client = None
    capital_client: CapitalComClient | None = None
    has_capital_credentials = all(
        value is not None and bool(value.get_secret_value())
        for value in (
            settings.capital_api_key,
            settings.capital_identifier,
            settings.capital_api_password,
        )
    )
    # Without broker credentials the runtime is intentionally not composed, so
    # that is not a degraded state and there is nothing to retry.
    runtime_expected = bool(_app.state.runtime_eligible and has_capital_credentials)
    if settings.role in {"all", "core"} and has_capital_credentials:
        try:
            _app.state.capital_account_fields = capital_account_field_map_from_config(
                configs["settings"].model_dump()
            )
        except ValueError as exc:
            _LOG.error(
                "Capital.com account mapping not verified; reconciliation disabled (%s)", exc
            )
        try:
            capital_client = (
                CapitalComTradingClient(settings)
                if _capital_execution_enabled(settings)
                else CapitalComClient(settings)
            )
            _app.state.capital_client = capital_client
            mapper = InstrumentMapper(configs["instruments"].model_dump(), capital_client)
            _app.state.instrument_mapper = mapper
            mapper.refresh_all()
        except Exception as exc:
            _app.state.instrument_mapper = None
            _LOG.warning("Capital.com instrument metadata unavailable (%s)", type(exc).__name__)
            if capital_client is not None:
                capital_client.close()
                capital_client = None
                _app.state.capital_client = None
    recorder: CapitalDataRecorder | None = None
    try:
        raw_instruments = configs["instruments"].model_dump()["instruments"]
        symbols_by_epic = {
            str(values["capital_epic"]): str(symbol)
            for symbol, values in raw_instruments.items()
            if isinstance(values, dict) and values.get("capital_epic")
        }
        workspace = Path(os.getenv("WORKSPACE_DIR", "/workspace"))
        lake_root = Path(os.getenv("DATA_LAKE_DIR", str(workspace / "data" / "lake")))
        holdout_root = Path(os.getenv("LAB_HOLDOUT_DIR", str(workspace / "data" / "holdout")))
        _app.state.lab_job_manager = LabJobManager(
            LabRunner(lake_root=lake_root, holdout_root=holdout_root)
        )
        status_path = Path(
            os.getenv("RECORDER_STATUS_PATH", str(workspace / "state" / "recorder.json"))
        )
        recorder = CapitalDataRecorder(
            ParquetCandleStore(lake_root),
            symbols_by_epic,
            status_path,
        )
    except Exception as exc:
        _LOG.warning("Recorder context unavailable (%s)", type(exc).__name__)
    runtime_retry_task: asyncio.Task[None] | None = None
    try:
        _install_runtime_services(
            _app,
            settings,
            configs,
            recorder=recorder,
            capital_client=capital_client,
            recorder_status_provider=data_recorder_status,
        )
    except Exception as exc:
        # Keep controls available while recording one clear fail-safe alert;
        # _start_runtime_if_configured will not compose a partial runtime.
        detail = _runtime_failure_detail(exc)
        _LOG.error("runtime alert: dependencies unavailable (%s)", detail)
        if runtime_expected:
            set_runtime_health("runtime_unavailable", detail)
        if runtime_expected:
            runtime_retry_task = asyncio.create_task(
                _runtime_retry_loop(
                    _app,
                    settings,
                    configs,
                    recorder=recorder,
                    capital_client=capital_client,
                    recorder_status_provider=data_recorder_status,
                )
            )

    # Reports run in the core process and use the same Telegram transport and
    # owner allow-list as the interactive channel.  Delivery is optional and
    # never blocks startup when SMTP/Telegram settings are absent.
    report_scheduler = getattr(_app.state, "runtime_services", None)
    report_scheduler = (
        report_scheduler.get("report_scheduler") if isinstance(report_scheduler, dict) else None
    )
    report_transport: TelegramBotTransport | None = None
    if report_scheduler is not None and hasattr(report_scheduler, "configure_delivery"):
        token = (
            settings.telegram_bot_token.get_secret_value()
            if settings.telegram_bot_token is not None
            else ""
        )
        owner_ids = tuple(
            value.strip()
            for value in (settings.telegram_owner_chat_ids or "").split(",")
            if value.strip()
        )
        report_transport = (
            TelegramBotTransport(token, label=os.getenv("ACCOUNT_LABEL") or None)
            if token and owner_ids
            else None
        )
        _app.state.report_telegram_transport = report_transport
        report_email = (
            _app.state.runtime_services.get("report_email")
            if isinstance(_app.state.runtime_services, dict)
            else None
        )
        report_scheduler.configure_delivery(
            telegram=report_transport,
            email=report_email,
            owner_chat_ids=owner_ids,
        )
        schedule_line = getattr(report_scheduler, "startup_schedule_line", None)
        if callable(schedule_line):
            schedule_text = schedule_line()
        else:
            schedule_text = "reports scheduled unknown next=unknown"
        email_state = "on" if bool(getattr(report_email, "enabled", False)) else "off"
        telegram_state = "on" if report_transport is not None else "off"
        _LOG.info("%s; email=%s telegram=%s", schedule_text, email_state, telegram_state)
    else:
        _LOG.info("reports scheduler disabled; email=off telegram=off")
    _start_runtime_if_configured(_app, settings, configs)
    runtime = getattr(_app.state, "runtime", None)
    if runtime is not None:
        try:
            await runtime.start()
            _start_tai_feed_tailer(_app)
            set_runtime_health(None)
        except Exception as exc:
            detail = _runtime_failure_detail(exc)
            _LOG.error("runtime alert: startup unavailable (%s)", detail)
            set_runtime_health("runtime_unavailable", detail)
            if runtime_retry_task is None and runtime_expected:
                runtime_retry_task = asyncio.create_task(
                    _runtime_retry_loop(
                        _app,
                        settings,
                        configs,
                        recorder=recorder,
                        capital_client=capital_client,
                        recorder_status_provider=data_recorder_status,
                    )
                )
    elif runtime_expected and runtime_retry_task is None:
        set_runtime_health("runtime_unavailable", "runtime composition unavailable")
        runtime_retry_task = asyncio.create_task(
            _runtime_retry_loop(
                _app,
                settings,
                configs,
                recorder=recorder,
                capital_client=capital_client,
                recorder_status_provider=data_recorder_status,
            )
        )
    # Keep the loaded schedule available to the report runner and channel wiring.
    # The scheduler is owned by the runtime process; exposing the validated config
    # here avoids duplicating config reads or accidentally using defaults.
    _app.state.report_schedule = configs["schedule"]
    if settings.role in {"all", "core"}:
        token = (
            settings.telegram_bot_token.get_secret_value()
            if settings.telegram_bot_token is not None
            else ""
        )
        owner_ids = tuple(
            value.strip()
            for value in (settings.telegram_owner_chat_ids or "").split(",")
            if value.strip()
        )
        if not token:
            _LOG.info("Telegram bot token is not configured; Telegram channel disabled")
        elif not owner_ids:
            _LOG.info("Telegram owner chat ids are not configured; Telegram channel disabled")
        else:
            source = _app.state.execution_control_source
            writer = _app.state.execution_control_writer

            def current_mode() -> ControlMode:
                if source is None:
                    return ControlMode.PAUSE
                try:
                    return source.read()
                except Exception:
                    return ControlMode.PAUSE

            def control_handler(command: str) -> str:
                modes = {
                    "/pause": ControlMode.PAUSE,
                    "/stop": ControlMode.PAUSE,
                    "/kill": ControlMode.KILL,
                }
                mode = modes.get(command)
                if mode is None or writer is None:
                    return "Execution control is unavailable; execution remains halted."
                try:
                    writer.set(mode)
                except Exception:
                    return "Execution control is unavailable; execution remains halted."
                return f"{command} accepted; execution mode is {mode.value}."

            def risk_override_handler(account: str | None, enabled: bool) -> str:
                """Apply only the short-lived P&L override in paper/demo mode."""
                if enabled and (
                    settings.trading_mode != "paper"
                    or settings.broker_env != "demo"
                    or settings.live_trading_enabled
                ):
                    return (
                        "Risk override is disabled outside paper/demo mode; risk remains enforced."
                    )
                controls = getattr(_app.state, "account_controls", None)
                setter = getattr(controls, "set_risk_override", None)
                if not callable(setter):
                    return "Risk override is unavailable; risk remains enforced."
                try:
                    setter(account, enabled=enabled, ttl_seconds=900)
                except Exception:
                    return "Risk override is unavailable; risk remains enforced."
                target = f" for account {account}" if account else " for all accounts"
                if enabled:
                    return (
                        f"Bounded P&L override enabled{target} for 15 minutes in paper/demo only. "
                        "Broker, reconciliation, stop and data-safety checks remain active."
                    )
                return (
                    f"Bounded P&L override disabled{target}; configured loss limits are enforced."
                )

            command_service = getattr(_app.state, "command_data_service", None)
            command_handlers = (
                command_service.handlers()
                if isinstance(command_service, CommandDataService)
                else {}
            )
            lab_manager = getattr(_app.state, "lab_job_manager", None)
            if isinstance(lab_manager, LabJobManager):
                command_handlers["/lab"] = lab_manager.handle
            history_engine = getattr(
                (getattr(_app.state, "runtime_services", None) or {}).get("audit_writer"),
                "engine",
                None,
            )

            def trades_handler(command: str) -> str:
                if history_engine is None:
                    return "Trade history is unavailable right now."
                requested = command.split()
                count = next(
                    (part for part in requested[1:] if part.isdecimal()),
                    "8",
                )
                return trade_history_text(history_engine, normalize_history_limit(count))

            command_handlers["/trades"] = trades_handler
            mission_board = MissionBoard(state_dir() / "mission.json")
            command_handlers["/discover"] = lambda command: handle_command(mission_board, command)

            base_status = command_handlers.get("/status")

            def status_handler(command: str) -> str:
                text = (
                    base_status(command)
                    if callable(base_status)
                    else "Trading status is unavailable right now."
                )
                # Each numbered worker owns its pause namespace.  Passing the
                # current account prevents the legacy Account 01 snapshot from
                # making Account 02 appear paused after a successful resume.
                lines = [
                    str(text),
                    *entry_state_lines(history_engine, current_mode, current_account_id()),
                ]
                lines.extend(_worker_status_lines(_app))
                return "\n".join(lines)

            def account_ready(account: str | None) -> bool:
                """Bounded readiness probe used before changing a worker control key."""
                from trader.api.account_proxy import worker_is_ready

                numbers = tuple(_extra_accounts(_app))
                if account is None:
                    return all(worker_is_ready(number) for number in numbers)
                if account == "01":
                    return True
                if account not in numbers:
                    return False
                return worker_is_ready(account)

            command_handlers["/status"] = status_handler
            # A worker answers the main process's read-only questions from these same handlers.
            _app.state.local_command_handlers = command_handlers

            # A worker draws only from its own data; without data it serves no chart at all.
            if isinstance(command_service, CommandDataService):
                chart_service = command_service
                _app.state.local_chart_renderer = lambda argument: chart_service.chart(
                    "/chart", argument
                )

            def render_chart(command: str, argument: str) -> bytes:
                if command == "/lab" and isinstance(lab_manager, LabJobManager):
                    return lab_manager.chart(command, argument)

                def local(rest: str) -> bytes:
                    if isinstance(command_service, CommandDataService):
                        return command_service.chart(command, rest)
                    return _chart_png(command, rest)

                return render_chart_for_accounts(
                    argument, local=local, workers=lambda: _extra_accounts(_app)
                )

            router = _build_chat_router(
                settings,
                configs,
                control_handler=control_handler,
                command_handlers=command_handlers,
                accounts=lambda: _extra_accounts(_app),
            )
            transport = _report_telegram_transport(_app.state, token)
            channel = TelegramChannel(
                transport,
                owner_ids,
                control_writer=writer,
                # The audit needs to distinguish an intentionally disabled
                # channel from a failed delivery; derive this from the real
                # token/owner configuration without changing either setting.
                enabled=bool(token and owner_ids),
                audit=(getattr(_app.state, "runtime_services", None) or {}).get("audit_writer"),
                current_mode=current_mode,
                router=router,
                render=_command_renderer(command_handlers, lambda: _extra_accounts(_app)),
                render_chart=render_chart,
                authorize_resume=lambda: settings.owner_totp_secret is None,
                resume_totp_secret=(
                    settings.owner_totp_secret.get_secret_value()
                    if settings.owner_totp_secret
                    else None
                ),
                accounts=getattr(_app.state, "account_controls", None),
                risk_override_handler=risk_override_handler,
                proposal_decision_handler=ProposalDecisionRecorder(
                    Path(os.getenv("PROPOSAL_ROOT", os.getenv("WORKSPACE_DIR", "/workspace")))
                ),
                proposal_nonce_store=NonceStore(
                    ttl_seconds=float(
                        os.getenv("PROPOSAL_NONCE_TTL_SECONDS", str(7 * 24 * 60 * 60))
                    ),
                    state_path=Path(
                        os.getenv(
                            "PROPOSAL_NONCE_PATH",
                            str(
                                Path(
                                    os.getenv(
                                        "PROPOSAL_ROOT", os.getenv("WORKSPACE_DIR", "/workspace")
                                    )
                                )
                                / "proposals"
                                / "nonces.json"
                            ),
                        )
                    ),
                ),
                account_ready=account_ready,
            )
            # Only the main bot listens for commands.  An extra account's process sends its
            # alerts and reports through the same bot but never competes for the updates.
            polling = os.getenv("TELEGRAM_POLLING", "on").strip().lower() not in {
                "off",
                "no",
                "0",
                "false",
            }
            publish_menu = getattr(transport, "set_commands", None)
            if polling and callable(publish_menu):
                try:
                    publish_menu(TELEGRAM_MENU)
                except Exception:  # noqa: BLE001 - a missing menu must not stop the bot
                    _LOG.warning("telegram command menu could not be published")
            if report_scheduler is not None and hasattr(report_scheduler, "configure_alert"):
                report_scheduler.configure_alert(channel.send_alert)
            stop_event = threading.Event()
            thread = threading.Thread(
                target=channel.run,
                kwargs={"stop": stop_event.is_set},
                name="telegram-long-poll",
                daemon=True,
            )
            _app.state.telegram_channel = channel
            _app.state.telegram_stop = stop_event
            if polling:
                _app.state.telegram_thread = thread
                thread.start()
            _LOG.info(
                "Telegram channel started owner_ids=%d polling=%s commands=[%s]",
                len(owner_ids),
                "on" if polling else "off (alerts only)",
                ",".join(sorted(getattr(TelegramChannel, "COMMANDS", ()))),
            )
    try:
        yield
    finally:
        if runtime_retry_task is not None:
            runtime_retry_task.cancel()
            try:
                await runtime_retry_task
            except asyncio.CancelledError:
                pass
        runtime = getattr(_app.state, "runtime", None)
        if runtime is not None:
            await runtime.stop()
        tai_feed_task = getattr(_app.state, "tai_feed_task", None)
        if tai_feed_task is not None:
            tai_feed_task.cancel()
            try:
                await tai_feed_task
            except asyncio.CancelledError:
                pass
        shutdown_event = getattr(_app.state, "telegram_stop", None)
        shutdown_thread = getattr(_app.state, "telegram_thread", None)
        if shutdown_event is not None:
            shutdown_event.set()
        if shutdown_thread is not None:
            shutdown_thread.join(timeout=0.5)
        if capital_client is not None:
            capital_client.close()
        set_tai_demo_health_provider(None)
        set_runtime_status_provider(None)


app = FastAPI(title="AI Trader", version="0.1.0", lifespan=lifespan)
app.include_router(control_router)
app.include_router(tradingview_router)
app.include_router(account_command_router)


TELEGRAM_MENU = (
    {"command": "status", "description": "Bot status and health"},
    {"command": "positions", "description": "Open positions"},
    {"command": "trades", "description": "Open positions or recent trade history"},
    {"command": "pnl", "description": "Profit and loss"},
    {"command": "risk", "description": "Risk limits and usage"},
    {"command": "report", "description": "Daily, weekly or monthly report"},
    {"command": "chart", "description": "Equity chart"},
    {"command": "discover", "description": "Research mission: <goal>, status or stop"},
    {"command": "pause", "description": "Pause new entries"},
    {"command": "resume", "description": "Resume entries (asks for your code)"},
    {"command": "risk_override", "description": "Bounded P&L override (paper/demo, owner code)"},
    {"command": "risk_override_off", "description": "Disable bounded P&L override"},
    {"command": "stop", "description": "Pause and close positions"},
    {"command": "kill", "description": "Emergency stop"},
    {"command": "help", "description": "List commands"},
)


@app.middleware("http")
async def _tunnel_serves_only_the_alert_route(request: Any, call_next: Any) -> Any:
    """Requests that arrive through a public tunnel may reach only the TradingView route.

    Tunnels add ``X-Forwarded-For``; a local request never carries it.  Health, control
    and every other route therefore stay unreachable from the internet.
    """
    forwarded = request.headers.get("x-forwarded-for") or request.headers.get("x-forwarded-host")
    if forwarded and request.url.path != "/webhooks/tradingview":
        from fastapi.responses import JSONResponse

        return JSONResponse({"detail": "not found"}, status_code=404)
    return await call_next(request)


@app.get("/health")
def health() -> dict[str, Any]:
    """Expose role and dependency health without credentials or sensitive details."""
    return health_payload()
