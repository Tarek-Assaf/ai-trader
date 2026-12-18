"""SQLAlchemy metadata shared by the runtime and Alembic migrations."""

from __future__ import annotations

from typing import Any, cast

from sqlalchemy import (
    JSON,
    BigInteger,
    Column,
    DateTime,
    Identity,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData()
TABLE_NAMES = (
    "cycles",
    "decisions",
    "trade_intents",
    "orders",
    "fills",
    "positions",
    "snapshots",
    "research_items",
    "lessons",
    "audit_log",
    "worker_heartbeats",
    "autoscale_events",
    "settings_versions",
    "strategy_stages",
    "experiment_ledger",
    "data_lineage",
)
_JSON = JSON().with_variant(cast(Any, JSONB)(), "postgresql")


def _record_table(name: str) -> Table:
    """Create a common record table with JSON payload and an optional cycle link."""
    columns = [
        Column("id", String(36), primary_key=True),
        Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    ]
    if name != "cycles":
        columns.append(Column("cycle_id", String(36), nullable=True, index=True))
    if name == "audit_log":
        columns.extend(
            [
                Column("sequence", BigInteger, Identity(), nullable=False, unique=True),
                Column("event_type", String(120), nullable=False),
                Column("payload", String, nullable=False),
                Column("prev_hash", String(64), nullable=False, server_default=""),
                Column("hash", String(64), nullable=False, server_default=""),
            ]
        )
    else:
        columns.append(Column("payload", _JSON, nullable=True))
    return Table(name, metadata, *cast(list[Any], columns))


tables: dict[str, Table] = {name: _record_table(name) for name in TABLE_NAMES}

tables["llm_usage"] = Table(
    "llm_usage",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("role", String(120), nullable=False),
    Column("model", String(240), nullable=False),
    Column("input_tokens", Integer, nullable=False, server_default="0"),
    Column("output_tokens", Integer, nullable=False, server_default="0"),
    Column("cost_usd", Numeric(18, 8), nullable=False, server_default="0"),
    Column("reserved_cost_usd", Numeric(18, 8), nullable=False),
    Column("latency_ms", Integer, nullable=False, server_default="0"),
    Column("outcome", String(32), nullable=False),
)
Index("ix_llm_usage_created_at", tables["llm_usage"].c.created_at)

tables["analysis_journal"] = Table(
    "analysis_journal",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("symbol", String(64), nullable=False),
    Column("timeframe", String(16), nullable=False),
    Column("source", String(32), nullable=False),
    Column("image_ref", String(512), nullable=True),
    Column("market_state", String(32), nullable=False),
    Column("bias", String(16), nullable=False),
    Column("key_levels", _JSON, nullable=False),
    Column("plan", _JSON, nullable=False),
    Column("reasons", String(600), nullable=False),
    Column("confidence", Numeric(5, 4), nullable=False),
    Column("status", String(16), nullable=False),
    Column("outcome", _JSON, nullable=True),
    Column("resolved_at", DateTime(timezone=True), nullable=True),
    Column("lesson", String(600), nullable=True),
)
Index("ix_analysis_journal_created_at", tables["analysis_journal"].c.created_at)

# T-338: durable, additive loss-autopsy data.  This is deliberately separate
# from the append-only audit log: the audit event remains the source of truth,
# while this table provides stable, queryable joins for reports.  It contains
# no broker handles and is written only after a broker result is recorded.
tables["trade_retention"] = Table(
    "trade_retention",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("cycle_id", String(120), nullable=True, index=True),
    Column("deal_id", String(120), nullable=False, unique=True),
    Column("epic", String(64), nullable=False),
    Column("direction", String(8), nullable=True),
    Column("leg", Integer, nullable=True),
    Column("entry_at", DateTime(timezone=True), nullable=True),
    Column("closed_at", DateTime(timezone=True), nullable=False),
    Column("entry_price", Numeric(24, 10), nullable=True),
    Column("close_price", Numeric(24, 10), nullable=True),
    Column("size", Numeric(24, 10), nullable=True),
    Column("pnl", Numeric(24, 10), nullable=False),
    Column("close_reason", String(120), nullable=True),
    Column("plan", _JSON, nullable=True),
    Column("entry_snapshot", _JSON, nullable=True),
    Column("candle_path", _JSON, nullable=True),
    Column("lifecycle", _JSON, nullable=False),
)
Index("ix_trade_retention_closed_at", tables["trade_retention"].c.closed_at)
