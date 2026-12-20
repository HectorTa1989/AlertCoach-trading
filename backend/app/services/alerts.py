from datetime import UTC, datetime
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Alert, AlertStatus, Plan, TriggerCondition, User, WebhookSource
from app.services.market_data import fetch_live_price
from app.services.push import send_push


def trigger_matches(alert: Alert, price: Decimal) -> bool:
    if alert.trigger_condition == TriggerCondition.ABOVE:
        return price >= alert.trigger_price
    if alert.trigger_condition == TriggerCondition.BELOW:
        return price <= alert.trigger_price
    return True


async def enforce_create_entitlement(
    db: AsyncSession,
    user: User,
    source: WebhookSource,
    expires_at: datetime | None,
) -> None:
    if user.plan == Plan.PRO:
        return
    if source == WebhookSource.TRADINGVIEW:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="TradingView webhooks require AlertCoach Pro",
        )
    if expires_at is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="alerts that never expire require AlertCoach Pro",
        )
    active = await db.scalar(
        select(func.count(Alert.id)).where(
            Alert.user_id == user.id,
            Alert.status == AlertStatus.ARMED,
        )
    )
    if (active or 0) >= 3:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Free accounts can have up to 3 armed alerts",
        )


async def fire_alert(
    db: AsyncSession,
    alert: Alert,
    user: User,
    fired_price: Decimal | None,
    enqueue_analysis: bool = True,
) -> bool:
    if alert.status != AlertStatus.ARMED:
        return False
    now = datetime.now(UTC)
    if alert.expires_at and alert.expires_at <= now:
        alert.status = AlertStatus.EXPIRED
        await db.commit()
        return False

    price = fired_price
    if price is None:
        try:
            price = await fetch_live_price(alert.ticker)
        except Exception as exc:
            raise HTTPException(status_code=502, detail="live price is unavailable") from exc
    if not trigger_matches(alert, price):
        raise HTTPException(status_code=409, detail="price does not meet the alert condition")

    alert.status = AlertStatus.FIRED
    alert.fired_at = now
    alert.fired_price = price
    try:
        alert.live_price = await fetch_live_price(alert.ticker)
    except Exception:
        alert.live_price = price
    await db.commit()
    await db.refresh(alert)

    await send_push(
        db,
        user,
        title=f"{alert.ticker} alert fired — ${price:,.2f}",
        body=f"Your {alert.direction.value} setup triggered. Tap to review your plan.",
        data={"alert_id": str(alert.id), "screen": "alert_detail"},
    )
    await db.commit()

    if enqueue_analysis and user.plan == Plan.PRO:
        from app.worker import enqueue_analysis_job

        await enqueue_analysis_job(str(alert.id))
    return True


async def find_webhook_match(
    db: AsyncSession, user: User, ticker: str, price: Decimal
) -> Alert | None:
    candidates = (
        await db.scalars(
            select(Alert)
            .options(selectinload(Alert.analysis))
            .where(
                Alert.user_id == user.id,
                Alert.ticker == ticker.upper(),
                Alert.status == AlertStatus.ARMED,
                Alert.webhook_source == WebhookSource.TRADINGVIEW,
            )
            .order_by(Alert.armed_at)
            .with_for_update(skip_locked=True)
        )
    ).all()
    return next((candidate for candidate in candidates if trigger_matches(candidate, price)), None)
