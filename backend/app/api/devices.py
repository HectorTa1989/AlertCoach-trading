from fastapi import APIRouter
from sqlalchemy import select

from app.dependencies import CurrentUser, DbSession
from app.models import Device
from app.schemas import DeviceRegister, MessageResponse

router = APIRouter(prefix="/devices", tags=["devices"])


@router.post("/register", response_model=MessageResponse)
async def register_device(
    payload: DeviceRegister, db: DbSession, user: CurrentUser
) -> MessageResponse:
    device = await db.scalar(select(Device).where(Device.token == payload.token))
    if device is None:
        db.add(Device(user_id=user.id, platform=payload.platform, token=payload.token))
    else:
        device.user_id = user.id
        device.platform = payload.platform
        device.active = True
    await db.commit()
    return MessageResponse(status="registered")

