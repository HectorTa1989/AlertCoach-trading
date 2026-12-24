import json
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import SecretStr
from starlette.requests import Request

from app.api import webhooks
from app.models import Plan


class FakeDB:
    def __init__(self, user):
        self.user = user
        self.commits = 0

    async def get(self, model, key):
        return self.user if self.user.id == key else None

    async def commit(self):
        self.commits += 1


def event_request(user_id, event_type, entitlement_ids=None):
    body = json.dumps({"event": {
        "app_user_id": str(user_id),
        "type": event_type,
        "entitlement_ids": entitlement_ids or [],
    }}).encode()

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    scope = {"type": "http", "method": "POST", "path": "/webhooks/revenuecat", "headers": []}
    return Request(scope, receive)


@pytest.mark.asyncio
async def test_revenuecat_webhook_grants_and_expires_pro(monkeypatch):
    monkeypatch.setattr(webhooks.settings, "revenuecat_webhook_secret", SecretStr("hook-secret"))
    user = SimpleNamespace(id=uuid.uuid4(), plan=Plan.FREE, revenuecat_id=None)
    db = FakeDB(user)

    purchased = await webhooks.revenuecat_webhook(
        event_request(user.id, "INITIAL_PURCHASE", ["alertcoach_pro"]), db, "Bearer hook-secret"
    )
    assert purchased.status == "processed"
    assert user.plan == Plan.PRO
    assert user.revenuecat_id == str(user.id)

    cancelled = await webhooks.revenuecat_webhook(
        event_request(user.id, "CANCELLATION", ["alertcoach_pro"]), db, "Bearer hook-secret"
    )
    assert cancelled.status == "ignored"
    assert user.plan == Plan.PRO

    expired = await webhooks.revenuecat_webhook(
        event_request(user.id, "EXPIRATION", ["alertcoach_pro"]), db, "Bearer hook-secret"
    )
    assert expired.status == "processed"
    assert user.plan == Plan.FREE
    assert db.commits == 3


@pytest.mark.asyncio
async def test_revenuecat_webhook_rejects_wrong_secret_and_entitlement(monkeypatch):
    monkeypatch.setattr(webhooks.settings, "revenuecat_webhook_secret", SecretStr("hook-secret"))
    user = SimpleNamespace(id=uuid.uuid4(), plan=Plan.FREE, revenuecat_id=None)
    db = FakeDB(user)

    with pytest.raises(HTTPException) as error:
        await webhooks.revenuecat_webhook(
            event_request(user.id, "INITIAL_PURCHASE", ["alertcoach_pro"]), db, "Bearer wrong"
        )
    assert error.value.status_code == 401

    ignored = await webhooks.revenuecat_webhook(
        event_request(user.id, "INITIAL_PURCHASE", ["other"]), db, "Bearer hook-secret"
    )
    assert ignored.status == "ignored"
    assert user.plan == Plan.FREE
