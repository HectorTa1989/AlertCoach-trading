"""Initial AlertCoach schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-08-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("google_id", sa.String(255), nullable=True),
        sa.Column("apple_id", sa.String(255), nullable=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("plan", sa.Enum("free", "pro", name="plan", native_enum=False), nullable=False),
        sa.Column("revenuecat_id", sa.String(255), nullable=True),
        sa.Column("webhook_token", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("apple_id", name="uq_users_apple_id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.UniqueConstraint("google_id", name="uq_users_google_id"),
        sa.UniqueConstraint("revenuecat_id", name="uq_users_revenuecat_id"),
        sa.UniqueConstraint("webhook_token", name="uq_users_webhook_token"),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_webhook_token", "users", ["webhook_token"])

    op.create_table(
        "alerts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("ticker", sa.String(16), nullable=False),
        sa.Column("trigger_price", sa.Numeric(18, 4), nullable=False),
        sa.Column("trigger_condition", sa.Enum("above", "below", "crosses", name="triggercondition", native_enum=False), nullable=False),
        sa.Column("entry_price", sa.Numeric(18, 4), nullable=False),
        sa.Column("stop_price", sa.Numeric(18, 4), nullable=False),
        sa.Column("target_price_1r", sa.Numeric(18, 4), nullable=False),
        sa.Column("target_price_2r", sa.Numeric(18, 4), nullable=False),
        sa.Column("direction", sa.Enum("long", "short", name="direction", native_enum=False), nullable=False),
        sa.Column("strategy_tag", sa.Enum("breakout", "pullback", "reversal", "earnings", "custom", name="strategytag", native_enum=False), nullable=False),
        sa.Column("thesis", sa.String(280), nullable=False),
        sa.Column("rules", sa.String(500), nullable=True),
        sa.Column("timeframe", sa.Enum("1h", "4h", "daily", "weekly", name="timeframe", native_enum=False), nullable=False),
        sa.Column("status", sa.Enum("armed", "fired", "expired", "cancelled", "logged", name="alertstatus", native_enum=False), nullable=False),
        sa.Column("armed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fired_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fired_price", sa.Numeric(18, 4), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("webhook_source", sa.Enum("tradingview", "manual", name="webhooksource", native_enum=False), nullable=False),
        sa.Column("live_price", sa.Numeric(18, 4), nullable=True),
        sa.Column("trade_taken", sa.Boolean(), nullable=True),
        sa.Column("actual_entry", sa.Numeric(18, 4), nullable=True),
        sa.Column("actual_exit", sa.Numeric(18, 4), nullable=True),
        sa.Column("actual_pnl", sa.Numeric(18, 4), nullable=True),
        sa.Column("r_multiple", sa.Numeric(10, 4), nullable=True),
        sa.Column("outcome_notes", sa.Text(), nullable=True),
        sa.Column("skipped_reason", sa.String(120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_alerts_user_id_users", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_alerts"),
    )
    op.create_index("ix_alerts_status", "alerts", ["status"])
    op.create_index("ix_alerts_ticker", "alerts", ["ticker"])
    op.create_index("ix_alerts_user_status", "alerts", ["user_id", "status"])
    op.create_index("ix_alerts_webhook_match", "alerts", ["user_id", "ticker", "status"])

    op.create_table(
        "alert_analyses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("alert_id", sa.Uuid(), nullable=False),
        sa.Column("setup_quality", sa.String(16), nullable=False),
        sa.Column("take_trade", sa.Boolean(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("key_risk", sa.Text(), nullable=False),
        sa.Column("slippage_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], name="fk_alert_analyses_alert_id_alerts", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_alert_analyses"),
        sa.UniqueConstraint("alert_id", name="uq_alert_analyses_alert_id"),
    )

    op.create_table(
        "devices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("platform", sa.Enum("android", "ios", name="deviceplatform", native_enum=False), nullable=False),
        sa.Column("token", sa.String(512), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_devices_user_id_users", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_devices"),
        sa.UniqueConstraint("token", name="uq_devices_token"),
    )


def downgrade() -> None:
    op.drop_table("devices")
    op.drop_table("alert_analyses")
    op.drop_index("ix_alerts_webhook_match", table_name="alerts")
    op.drop_index("ix_alerts_user_status", table_name="alerts")
    op.drop_index("ix_alerts_ticker", table_name="alerts")
    op.drop_index("ix_alerts_status", table_name="alerts")
    op.drop_table("alerts")
    op.drop_index("ix_users_webhook_token", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")

