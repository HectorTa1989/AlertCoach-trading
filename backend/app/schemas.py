import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models import (
    AlertStatus,
    DevicePlatform,
    Direction,
    Plan,
    StrategyTag,
    Timeframe,
    TriggerCondition,
    WebhookSource,
)


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AuthRequest(BaseModel):
    identity_token: str = Field(min_length=1)


class UserRead(ApiModel):
    id: uuid.UUID
    email: EmailStr
    plan: Plan
    webhook_token: str
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class AlertBase(BaseModel):
    ticker: str = Field(min_length=1, max_length=16, pattern=r"^[A-Za-z0-9.\-]+$")
    trigger_price: Decimal = Field(gt=0)
    trigger_condition: TriggerCondition
    entry_price: Decimal = Field(gt=0)
    stop_price: Decimal = Field(gt=0)
    target_price_1r: Decimal = Field(gt=0)
    target_price_2r: Decimal = Field(gt=0)
    direction: Direction
    strategy_tag: StrategyTag
    thesis: str = Field(min_length=10, max_length=280)
    rules: str | None = Field(default=None, max_length=500)
    timeframe: Timeframe
    expires_at: datetime | None = None
    webhook_source: WebhookSource = WebhookSource.MANUAL

    @model_validator(mode="after")
    def validate_trade_geometry(self) -> "AlertBase":
        if self.direction == Direction.LONG:
            valid = (
                self.stop_price
                < self.entry_price
                < self.target_price_1r
                <= self.target_price_2r
            )
        else:
            valid = (
                self.stop_price
                > self.entry_price
                > self.target_price_1r
                >= self.target_price_2r
            )
        if not valid:
            raise ValueError("stop, entry, and targets do not match the selected direction")
        return self


class AlertCreate(AlertBase):
    pass


class AlertUpdate(AlertBase):
    pass


class AlertAnalysisRead(ApiModel):
    setup_quality: str
    take_trade: bool
    reasoning: str
    key_risk: str
    slippage_note: str | None
    created_at: datetime


class AlertRead(AlertBase, ApiModel):
    id: uuid.UUID
    user_id: uuid.UUID
    status: AlertStatus
    armed_at: datetime
    fired_at: datetime | None
    fired_price: Decimal | None
    live_price: Decimal | None
    trade_taken: bool | None
    actual_entry: Decimal | None
    actual_exit: Decimal | None
    actual_pnl: Decimal | None
    r_multiple: Decimal | None
    outcome_notes: str | None
    skipped_reason: str | None
    analysis: AlertAnalysisRead | None


class FireRequest(BaseModel):
    price: Decimal | None = Field(default=None, gt=0)


class OutcomeCreate(BaseModel):
    trade_taken: bool
    actual_entry: Decimal | None = Field(default=None, gt=0)
    actual_exit: Decimal | None = Field(default=None, gt=0)
    outcome_notes: str | None = Field(default=None, max_length=2000)
    skipped_reason: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def require_taken_fields(self) -> "OutcomeCreate":
        if self.trade_taken and self.actual_entry is None:
            raise ValueError("actual_entry is required when a trade was taken")
        if not self.trade_taken and not self.skipped_reason:
            raise ValueError("skipped_reason is required when a trade was skipped")
        return self


class DeviceRegister(BaseModel):
    platform: DevicePlatform
    token: str = Field(min_length=16, max_length=512)


class WebhookPayload(BaseModel):
    ticker: str = Field(min_length=1, max_length=16)
    price: Decimal = Field(gt=0)
    alert_name: str | None = Field(default=None, max_length=200)


class StatsRead(BaseModel):
    alerts_armed: int
    alerts_fired: int
    hit_rate: float
    trades_taken: int
    trades_skipped: int
    win_rate: float
    average_r: float
    expectancy_r: float
    skipped_reasons: dict[str, int]
    strategy_breakdown: dict[str, dict[str, float | int]]


class MessageResponse(BaseModel):
    status: str


class QuoteRead(BaseModel):
    ticker: str
    price: Decimal
