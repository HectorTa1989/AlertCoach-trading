import hmac
import uuid
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request
from redis.asyncio import Redis
from sqlalchemy import select

from app.config import get_settings
from app.dependencies import CurrentUser, DbSession
from app.models import Alert, AlertStatus, Plan, User, WebhookSource
from app.schemas import MessageResponse, WebhookPayload
from app.services.alerts import find_webhook_match, fire_alert

settings = get_settings()
router = APIRouter(prefix="/webhooks", tags=["webhooks"])

_GRANT_EVENTS = {"INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION", "PRODUCT_CHANGE"}
_REVOKE_EVENTS = {"EXPIRATION"}


def _event_entitles_pro(event: dict[str, Any]) -> bool:
    """Accept only events that explicitly mention our configured entitlement."""
    entitlement_ids = event.get("entitlement_ids") or []
    return settings.revenuecat_entitlement_id in entitlement_ids


async def _check_rate_limit(token: str, request: Request) -> None:
    redis: Redis | None = getattr(request.app.state, "redis", None)
    if redis is None:
        return
    key = f"webhook-rate:{token}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, 60)
    if count > settings.webhook_rate_limit_per_minute:
        raise HTTPException(status_code=429, detail="webhook rate limit exceeded")


@router.post("/alert/{token}", response_model=MessageResponse)
async def tradingview_webhook(
    token: str, payload: WebhookPayload, request: Request, db: DbSession
) -> MessageResponse:
    await _check_rate_limit(token, request)
    user = await db.scalar(select(User).where(User.webhook_token == token))
    if user is None:
        raise HTTPException(status_code=404, detail="webhook token not found")
    if user.plan != Plan.PRO:
        raise HTTPException(status_code=403, detail="webhooks require AlertCoach Pro")
    alert = await find_webhook_match(db, user, payload.ticker.upper(), payload.price)
    if alert is None:
        return MessageResponse(status="no_matching_alert")
    fired = await fire_alert(db, alert, user, payload.price)
    return MessageResponse(status="processed" if fired else "already_processed")


@router.post("/revenuecat", response_model=MessageResponse)
async def revenuecat_webhook(
    request: Request,
    db: DbSession,
    authorization: str | None = Header(default=None),
) -> MessageResponse:
    expected = settings.revenuecat_webhook_secret
    if expected is None:
        raise HTTPException(status_code=503, detail="RevenueCat webhook is not configured")
    supplied = authorization.removeprefix("Bearer ") if authorization else ""
    if not hmac.compare_digest(supplied, expected.get_secret_value()):
        raise HTTPException(status_code=401, detail="invalid webhook authorization")
    payload = await request.json()
    event = payload.get("event", {})
    app_user_id = event.get("app_user_id")
    if not app_user_id:
        raise HTTPException(status_code=422, detail="missing app_user_id")
    try:
        user_id = uuid.UUID(app_user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail="app_user_id must be the AlertCoach user UUID"
        ) from exc
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="user not found")
    event_type = event.get("type", "")
    if event_type in _GRANT_EVENTS and _event_entitles_pro(event):
        user.plan = Plan.PRO
    elif event_type in _REVOKE_EVENTS and _event_entitles_pro(event):
        user.plan = Plan.FREE
    elif event_type not in _GRANT_EVENTS | _REVOKE_EVENTS:
        # CANCELLATION, BILLING_ISSUE, and TRANSFER are not entitlement state
        # changes by themselves. RevenueCat remains the source of truth.
        user.revenuecat_id = app_user_id
        await db.commit()
        return MessageResponse(status="ignored")
    elif not _event_entitles_pro(event):
        return MessageResponse(status="ignored")
    user.revenuecat_id = app_user_id
    await db.commit()
    return MessageResponse(status="processed")


@router.post("/test", response_model=MessageResponse)
async def test_webhook(db: DbSession, user: CurrentUser) -> MessageResponse:
    if user.plan != Plan.PRO:
        raise HTTPException(status_code=403, detail="webhook testing requires AlertCoach Pro")
    alert = await db.scalar(
        select(Alert)
        .where(
            Alert.user_id == user.id,
            Alert.status == AlertStatus.ARMED,
            Alert.webhook_source == WebhookSource.TRADINGVIEW,
        )
        .order_by(Alert.armed_at)
        .with_for_update(skip_locked=True)
    )
    if alert is None:
        raise HTTPException(status_code=409, detail="arm a TradingView alert before testing")
    fired = await fire_alert(db, alert, user, alert.trigger_price)
    return MessageResponse(status="processed" if fired else "already_processed")
