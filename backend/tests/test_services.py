from decimal import Decimal

from app.models import Alert, TriggerCondition
from app.services.alerts import trigger_matches


def test_above_condition_includes_trigger_price() -> None:
    alert = Alert(trigger_condition=TriggerCondition.ABOVE, trigger_price=Decimal("42"))
    assert trigger_matches(alert, Decimal("42")) is True
    assert trigger_matches(alert, Decimal("41.99")) is False


def test_below_condition_includes_trigger_price() -> None:
    alert = Alert(trigger_condition=TriggerCondition.BELOW, trigger_price=Decimal("42"))
    assert trigger_matches(alert, Decimal("42")) is True
    assert trigger_matches(alert, Decimal("42.01")) is False


def test_crosses_condition_accepts_webhook_cross_event() -> None:
    alert = Alert(trigger_condition=TriggerCondition.CROSSES, trigger_price=Decimal("42"))
    assert trigger_matches(alert, Decimal("40")) is True

