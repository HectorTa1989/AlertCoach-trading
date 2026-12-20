from collections import Counter, defaultdict

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.dependencies import CurrentUser, DbSession
from app.models import Alert, AlertStatus, Plan
from app.schemas import StatsRead

router = APIRouter(tags=["stats"])


@router.get("/stats", response_model=StatsRead)
async def stats(db: DbSession, user: CurrentUser) -> StatsRead:
    if user.plan != Plan.PRO:
        raise HTTPException(status_code=403, detail="stats require AlertCoach Pro")
    alerts = list((await db.scalars(select(Alert).where(Alert.user_id == user.id))).all())
    armed = sum(alert.status == AlertStatus.ARMED for alert in alerts)
    fired_alerts = [alert for alert in alerts if alert.fired_at is not None]
    taken = [alert for alert in fired_alerts if alert.trade_taken is True]
    skipped = [alert for alert in fired_alerts if alert.trade_taken is False]
    closed = [alert for alert in taken if alert.r_multiple is not None]
    wins = [alert for alert in closed if alert.r_multiple and alert.r_multiple > 0]
    average_r = sum(float(alert.r_multiple or 0) for alert in closed) / len(closed) if closed else 0
    reasons = Counter(alert.skipped_reason for alert in skipped if alert.skipped_reason)

    grouped: dict[str, list[Alert]] = defaultdict(list)
    for alert in closed:
        grouped[alert.strategy_tag.value].append(alert)
    strategy_breakdown = {}
    for strategy, values in grouped.items():
        strategy_wins = sum(bool(item.r_multiple and item.r_multiple > 0) for item in values)
        strategy_breakdown[strategy] = {
            "trades": len(values),
            "win_rate": round(strategy_wins / len(values), 4),
            "average_r": round(
                sum(float(item.r_multiple or 0) for item in values) / len(values), 4
            ),
        }

    return StatsRead(
        alerts_armed=armed,
        alerts_fired=len(fired_alerts),
        hit_rate=round(len(fired_alerts) / len(alerts), 4) if alerts else 0,
        trades_taken=len(taken),
        trades_skipped=len(skipped),
        win_rate=round(len(wins) / len(closed), 4) if closed else 0,
        average_r=round(average_r, 4),
        expectancy_r=round(
            sum(float(alert.r_multiple or 0) for alert in closed) / len(fired_alerts), 4
        )
        if fired_alerts
        else 0,
        skipped_reasons=dict(reasons),
        strategy_breakdown=strategy_breakdown,
    )
