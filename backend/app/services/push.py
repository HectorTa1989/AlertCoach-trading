import asyncio
import json
import time
from pathlib import Path
from typing import Any

import httpx
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Device, DevicePlatform, User

settings = get_settings()
_firebase_app: Any | None = None


def _firebase() -> Any | None:
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app
    if not settings.firebase_credentials_json:
        return None
    import firebase_admin
    from firebase_admin import credentials

    value = settings.firebase_credentials_json
    if value.lstrip().startswith("{"):
        certificate = credentials.Certificate(json.loads(value))
    else:
        certificate = credentials.Certificate(value)
    _firebase_app = firebase_admin.initialize_app(certificate)
    return _firebase_app


async def _send_fcm(token: str, title: str, body: str, data: dict[str, str]) -> None:
    app = _firebase()
    if app is None:
        return
    from firebase_admin import messaging

    message = messaging.Message(
        token=token,
        notification=messaging.Notification(title=title, body=body),
        data=data,
        android=messaging.AndroidConfig(priority="high"),
    )
    await asyncio.to_thread(messaging.send, message, app=app)


def _apns_provider_token() -> str:
    if not all([settings.apns_key_id, settings.apns_team_id, settings.apns_key_path]):
        raise RuntimeError("APNs is not configured")
    private_key = Path(settings.apns_key_path).read_text(encoding="utf-8")
    return jwt.encode(
        {"iss": settings.apns_team_id, "iat": int(time.time())},
        private_key,
        algorithm="ES256",
        headers={"kid": settings.apns_key_id},
    )


async def _send_apns(token: str, title: str, body: str, data: dict[str, str]) -> None:
    if not all([settings.apns_key_id, settings.apns_team_id, settings.apns_key_path]):
        return
    host = "https://api.sandbox.push.apple.com" if settings.apns_use_sandbox else "https://api.push.apple.com"
    payload: dict[str, Any] = {
        "aps": {"alert": {"title": title, "body": body}, "sound": "default"},
        **data,
    }
    headers = {
        "authorization": f"bearer {_apns_provider_token()}",
        "apns-topic": settings.apns_bundle_id,
        "apns-push-type": "alert",
        "apns-priority": "10",
    }
    async with httpx.AsyncClient(http2=True, timeout=10) as client:
        response = await client.post(f"{host}/3/device/{token}", json=payload, headers=headers)
        response.raise_for_status()


async def send_push(
    db: AsyncSession,
    user: User,
    title: str,
    body: str,
    data: dict[str, str],
) -> None:
    devices = (
        await db.scalars(select(Device).where(Device.user_id == user.id, Device.active.is_(True)))
    ).all()
    results = await asyncio.gather(
        *[
            _send_fcm(device.token, title, body, data)
            if device.platform == DevicePlatform.ANDROID
            else _send_apns(device.token, title, body, data)
            for device in devices
        ],
        return_exceptions=True,
    )
    for device, result in zip(devices, results, strict=True):
        if isinstance(result, httpx.HTTPStatusError) and result.response.status_code in {400, 410}:
            device.active = False
    await db.flush()
