import enum
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Plan(enum.StrEnum):
    FREE = "free"
    PRO = "pro"


class AlertStatus(enum.StrEnum):
    ARMED = "armed"
    FIRED = "fired"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    LOGGED = "logged"


class TriggerCondition(enum.StrEnum):
    ABOVE = "above"
    BELOW = "below"
    CROSSES = "crosses"


class Direction(enum.StrEnum):
    LONG = "long"
    SHORT = "short"


class StrategyTag(enum.StrEnum):
    BREAKOUT = "breakout"
    PULLBACK = "pullback"
    REVERSAL = "reversal"
    EARNINGS = "earnings"
    CUSTOM = "custom"


class Timeframe(enum.StrEnum):
    ONE_HOUR = "1h"
    FOUR_HOUR = "4h"
    DAILY = "daily"
    WEEKLY = "weekly"


class WebhookSource(enum.StrEnum):
    TRADINGVIEW = "tradingview"
    MANUAL = "manual"


class DevicePlatform(enum.StrEnum):
    ANDROID = "android"
    IOS = "ios"


def db_enum(enum_type: type[enum.Enum]) -> Enum:
    return Enum(
        enum_type,
        native_enum=False,
        values_callable=lambda members: [member.value for member in members],
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    google_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    apple_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    plan: Mapped[Plan] = mapped_column(db_enum(Plan), default=Plan.FREE)
    revenuecat_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    webhook_token: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, default=lambda: uuid.uuid4().hex
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    alerts: Mapped[list["Alert"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    devices: Mapped[list["Device"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_user_status", "user_id", "status"),
        Index("ix_alerts_webhook_match", "user_id", "ticker", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))

    ticker: Mapped[str] = mapped_column(String(16), index=True)
    trigger_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    trigger_condition: Mapped[TriggerCondition] = mapped_column(db_enum(TriggerCondition))

    entry_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    stop_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    target_price_1r: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    target_price_2r: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    direction: Mapped[Direction] = mapped_column(db_enum(Direction))
    strategy_tag: Mapped[StrategyTag] = mapped_column(db_enum(StrategyTag))
    thesis: Mapped[str] = mapped_column(String(280))
    rules: Mapped[str | None] = mapped_column(String(500))
    timeframe: Mapped[Timeframe] = mapped_column(db_enum(Timeframe))

    status: Mapped[AlertStatus] = mapped_column(
        db_enum(AlertStatus), default=AlertStatus.ARMED, index=True
    )
    armed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    fired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fired_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    webhook_source: Mapped[WebhookSource] = mapped_column(
        db_enum(WebhookSource), default=WebhookSource.MANUAL
    )
    live_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))

    trade_taken: Mapped[bool | None] = mapped_column(Boolean)
    actual_entry: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    actual_exit: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    actual_pnl: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    r_multiple: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    outcome_notes: Mapped[str | None] = mapped_column(Text)
    skipped_reason: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="alerts")
    analysis: Mapped["AlertAnalysis | None"] = relationship(
        back_populates="alert", cascade="all, delete-orphan", uselist=False
    )


class AlertAnalysis(Base):
    __tablename__ = "alert_analyses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    alert_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("alerts.id", ondelete="CASCADE"), unique=True
    )
    setup_quality: Mapped[str] = mapped_column(String(16))
    take_trade: Mapped[bool] = mapped_column(Boolean)
    reasoning: Mapped[str] = mapped_column(Text)
    key_risk: Mapped[str] = mapped_column(Text)
    slippage_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    alert: Mapped[Alert] = relationship(back_populates="analysis")


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    platform: Mapped[DevicePlatform] = mapped_column(db_enum(DevicePlatform))
    token: Mapped[str] = mapped_column(String(512), unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="devices")
