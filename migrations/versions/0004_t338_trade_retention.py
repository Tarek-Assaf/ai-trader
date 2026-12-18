"""Add the additive trade-retention table for deterministic loss autopsies."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_t338_trade_retention"
down_revision = "0003_t150_analysis_journal"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("trade_retention"):
        return
    json_type = sa.JSON()
    op.create_table(
        "trade_retention",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("cycle_id", sa.String(length=120), nullable=True),
        sa.Column("deal_id", sa.String(length=120), nullable=False),
        sa.Column("epic", sa.String(length=64), nullable=False),
        sa.Column("direction", sa.String(length=8), nullable=True),
        sa.Column("leg", sa.Integer(), nullable=True),
        sa.Column("entry_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("entry_price", sa.Numeric(24, 10), nullable=True),
        sa.Column("close_price", sa.Numeric(24, 10), nullable=True),
        sa.Column("size", sa.Numeric(24, 10), nullable=True),
        sa.Column("pnl", sa.Numeric(24, 10), nullable=False),
        sa.Column("close_reason", sa.String(length=120), nullable=True),
        sa.Column("plan", json_type, nullable=True),
        sa.Column("entry_snapshot", json_type, nullable=True),
        sa.Column("candle_path", json_type, nullable=True),
        sa.Column("lifecycle", json_type, nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("deal_id"),
    )
    op.create_index("ix_trade_retention_cycle_id", "trade_retention", ["cycle_id"])
    op.create_index("ix_trade_retention_closed_at", "trade_retention", ["closed_at"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("trade_retention"):
        op.drop_index("ix_trade_retention_closed_at", table_name="trade_retention")
        op.drop_index("ix_trade_retention_cycle_id", table_name="trade_retention")
        op.drop_table("trade_retention")
