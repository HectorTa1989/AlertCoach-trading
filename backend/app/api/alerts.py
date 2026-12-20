import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.dependencies import CurrentUser, DbSession
from app.models import Alert, AlertStatus, Direction
from app.schemas import (
    AlertCreate,
    AlertRead,
    AlertUpdate,
    FireRequest,
    MessageResponse,
    OutcomeCreate,
)
from app.services.alerts import enforce_create_entitlement, fire_alert

router = APIRouter(prefix="/alerts", tags=["alerts"])


async def _owned_alert(db: DbSession, user: CurrentUser, alert_id: uuid.UUID) -> Alert:
    alert = await db.scalar(
        select(Alert)
        .options(selectinload(Alert.analysis))
        .where(Alert.id == alert_id, Alert.user_id == user.id)
    )
    if alert is None:
        raise HTTPException(status_code=404, detail="alert not found")
    return alert


@router.get("", response_model=list[AlertRead])
async def list_alerts(
    db: DbSession,
    user: CurrentUser,
    alert_status: Annotated[AlertStatus | None, Query(alias="status")] = None,
) -> list[Alert]:
    query = (
        select(Alert)
        .options(selectinload(Alert.analysis))
        .where(Alert.user_id == user.id)
        .order_by(Alert.armed_at.desc())
    )
    if alert_status:
        query = query.where(Alert.status == alert_status)
    return list((await db.scalars(query)).all())


@router.post("", response_model=AlertRead, status_code=status.HTTP_201_CREATED)
async def create_alert(payload: AlertCreate, db: DbSession, user: CurrentUser) -> Alert:
    await enforce_create_entitlement(db, user, payload.webhook_source, payload.expires_at)
    alert = Alert(user_id=user.id, **payload.model_dump())
    alert.ticker = alert.ticker.upper()
    db.add(alert)
    await db.commit()
    return await _owned_alert(db, user, alert.id)


@router.get("/{alert_id}", response_model=AlertRead)
async def get_alert(alert_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Alert:
    return await _owned_alert(db, user, alert_id)


@router.put("/{alert_id}", response_model=AlertRead)
async def update_alert(
    alert_id: uuid.UUID, payload: AlertUpdate, db: DbSession, user: CurrentUser
) -> Alert:
    alert = await _owned_alert(db, user, alert_id)
    if alert.status != AlertStatus.ARMED:
        raise HTTPException(status_code=409, detail="only armed alerts can be edited")
    await enforce_create_entitlement(db, user, payload.webhook_source, payload.expires_at)
    for key, value in payload.model_dump().items():
        setattr(alert, key, value)
    alert.ticker = alert.ticker.upper()
    await db.commit()
    return await _owned_alert(db, user, alert.id)


@router.delete("/{alert_id}", response_model=MessageResponse)
async def cancel_alert(alert_id: uuid.UUID, db: DbSession, user: CurrentUser) -> MessageResponse:
    alert = await _owned_alert(db, user, alert_id)
    if alert.status in {AlertStatus.LOGGED, AlertStatus.CANCELLED}:
        return MessageResponse(status="already_final")
    alert.status = AlertStatus.CANCELLED
    await db.commit()
    return MessageResponse(status="cancelled")


@router.post("/{alert_id}/fire", response_model=MessageResponse)
async def manually_fire_alert(
    alert_id: uuid.UUID,
    payload: FireRequest,
    db: DbSession,
    user: CurrentUser,
) -> MessageResponse:
    alert = await _owned_alert(db, user, alert_id)
    fired = await fire_alert(db, alert, user, payload.price)
    return MessageResponse(status="processed" if fired else "already_processed")


@router.post("/{alert_id}/log-outcome", response_model=AlertRead)
async def log_outcome(
    alert_id: uuid.UUID,
    payload: OutcomeCreate,
    db: DbSession,
    user: CurrentUser,
) -> Alert:
    alert = await _owned_alert(db, user, alert_id)
    if alert.status not in {AlertStatus.FIRED, AlertStatus.LOGGED}:
        raise HTTPException(status_code=409, detail="only fired alerts can be logged")
    alert.trade_taken = payload.trade_taken
    alert.actual_entry = payload.actual_entry
    alert.actual_exit = payload.actual_exit
    alert.outcome_notes = payload.outcome_notes
    alert.skipped_reason = payload.skipped_reason
    if payload.trade_taken and payload.actual_entry and payload.actual_exit:
        multiplier = Decimal("1") if alert.direction == Direction.LONG else Decimal("-1")
        alert.actual_pnl = (payload.actual_exit - payload.actual_entry) * multiplier
        planned_risk = abs(alert.entry_price - alert.stop_price)
        alert.r_multiple = alert.actual_pnl / planned_risk if planned_risk else None
    alert.status = AlertStatus.LOGGED
    await db.commit()
    return await _owned_alert(db, user, alert.id)
