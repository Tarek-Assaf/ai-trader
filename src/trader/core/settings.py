"""Validated environment settings; secret values are never included in reprs."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class EnvironmentSettings(BaseSettings):
    """Environment-only application settings with safe trading defaults."""

    model_config = SettingsConfigDict(
        case_sensitive=False,
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    role: Literal["all", "core", "worker", "backtest"] = "all"
    trading_mode: Literal["paper", "auto"] = "paper"
    broker_env: Literal["demo", "live"] = "demo"
    live_trading_enabled: bool = False
    tai_demo_experiment: bool = False
    # T-186 remains a no-order dry run until the owner explicitly changes it.
    tai_demo_dry_run: bool = True
    # Match TradingView's realtime request.security value; closed is for parity
    # backtests and can be selected explicitly while investigating a signal.
    tai_demo_ha_mode: Literal["closed", "forming"] = "forming"
    tai_demo_base_lot: Decimal = Decimal("0.1")
    # New accounts use the standard $1,000 baseline unless an owner explicitly
    # sets a different value.  ``0`` remains an explicit opt-in to the legacy
    # broker-recorded baseline.
    tai_demo_start_balance: Decimal = Decimal("1000")
    # A single broker position is the safe default.  The runner manages TP1/TP2
    # partial closes and TP3 on that position, so entry is one idempotent broker
    # mutation rather than three independent open/confirm requests.  Three-leg
    # entry remains an explicit paper/demo opt-in for controlled experiments.
    tai_demo_three_legs: bool = False
    # T-336 shadow comparison is file-only and disabled until the owner accepts
    # the wiring review; it never reaches the broker or demo order manager.
    t336_shadow_enabled: bool = False
    # Explicit owner-directed sizing experiment.  This is only accepted by the
    # Tai demo wiring when broker_env=demo, trading_mode=paper, and live trading
    # is disabled; it never weakens live-order safety controls.
    tai_demo_bypass_guardian: bool = False
    # T-320 staged demo-only path; keep the measured sequential path by default.
    execution_staged_leg_submission: bool = False
    # T-320 concurrent three-leg demo-only path.  It is opt-in until the
    # shared-client and failure-state tests have been accepted.
    execution_concurrent_leg_submission: bool = False
    # Owner decision 2026-11-30: when TradingView drives the entry, the risk-percent cap and the
    # daily/weekly loss limits do not stop the trade (demo/paper only; ignored for any other
    # environment).  Kill, pause, stop and target requirements and broker rules still apply.
    tradingview_skips_risk_limits: bool = True
    # Owner decision D-100 (2026-12-09, overrides the D-091 default): TradingView demo entries
    # are also not stopped by the 10% drawdown halt.  Demo/paper only, ignored for any other
    # environment.  Market-open, stop and target, broker rules, kill and pause still apply.
    tradingview_skips_drawdown_halt: bool = True
    approval_mode: bool = False
    capital_api_key: SecretStr | None = None
    capital_identifier: SecretStr | None = None
    capital_api_password: SecretStr | None = None
    llm_provider: str | None = None
    anthropic_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    database_url: SecretStr | None = None
    redis_url: SecretStr | None = None
    runpod_api_key: SecretStr | None = None
    runpod_network_volume_id: str | None = None
    telegram_bot_token: SecretStr | None = None
    # TELEGRAM_CHAT_ID is accepted as an alias: the Pod was provisioned with that name.
    telegram_owner_chat_ids: str | None = Field(
        default=None,
        validation_alias=AliasChoices("telegram_owner_chat_ids", "telegram_chat_id"),
    )
    owner_totp_secret: SecretStr | None = None
    control_api_token: SecretStr | None = None
    smtp_host: str | None = None
    smtp_port: int | None = None
    smtp_user: SecretStr | None = None
    smtp_password: SecretStr | None = None
    report_email_to: str | None = None
    github_token: SecretStr | None = None
    hf_token: SecretStr | None = None
    search_api_key: SecretStr | None = None
    news_api_key: SecretStr | None = None
    fred_api_key: SecretStr | None = None

    def sensitive_values(self) -> tuple[str, ...]:
        """Return explicitly provided secret values for logger redaction."""
        values: list[str] = []
        for name in type(self).model_fields:
            value = getattr(self, name)
            if isinstance(value, SecretStr):
                secret = value.get_secret_value()
                if secret:
                    values.append(secret)
        return tuple(values)
