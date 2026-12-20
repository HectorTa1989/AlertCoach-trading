from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.models import Direction, StrategyTag, Timeframe, TriggerCondition
from app.schemas import AlertCreate, OutcomeCreate


def alert_payload(**overrides):
    payload = {
        "ticker": "AAPL",
        "trigger_price": Decimal("225"),
        "trigger_condition": TriggerCondition.ABOVE,
        "entry_price": Decimal("225.50"),
        "stop_price": Decimal("222"),
        "target_price_1r": Decimal("229"),
        "target_price_2r": Decimal("232.50"),
        "direction": Direction.LONG,
        "strategy_tag": StrategyTag.BREAKOUT,
        "thesis": "Price is testing a multi-week breakout level.",
        "rules": "Only enter after confirmation.",
        "timeframe": Timeframe.DAILY,
    }
    payload.update(overrides)
    return payload


def test_long_trade_geometry_is_validated() -> None:
    alert = AlertCreate(**alert_payload())
    assert alert.target_price_2r > alert.target_price_1r > alert.entry_price > alert.stop_price


def test_invalid_long_stop_is_rejected() -> None:
    with pytest.raises(ValidationError, match="selected direction"):
        AlertCreate(**alert_payload(stop_price=Decimal("230")))


def test_short_trade_geometry_is_validated() -> None:
    alert = AlertCreate(
        **alert_payload(
            direction=Direction.SHORT,
            entry_price=Decimal("100"),
            stop_price=Decimal("103"),
            target_price_1r=Decimal("97"),
            target_price_2r=Decimal("94"),
        )
    )
    assert alert.stop_price > alert.entry_price > alert.target_price_1r > alert.target_price_2r


def test_skipped_outcome_requires_reason() -> None:
    with pytest.raises(ValidationError, match="skipped_reason"):
        OutcomeCreate(trade_taken=False)

