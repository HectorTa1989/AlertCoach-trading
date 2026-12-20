import uuid
from datetime import UTC, datetime

from arq import create_pool
from arq.connections import RedisSettings
from sqlalchemy import update
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.database import SessionLocal
from app.models import Alert, AlertAnalysis, AlertStatus
from app.services.ai import generate_analysis
from app.services.push import send_push

settings = get_settings()


def redis_settings() -> RedisSettings:
    return RedisSettings.from_dsn(settings.redis_url)


async def enqueue_analysis_job(alert_id: str) -> None:
    try:
        redis = await create_pool(redis_settings())
        await redis.enqueue_job(
            "generate_ai_analysis_job", alert_id, _job_id=f"analysis:{alert_id}"
        )
        await redis.close()
    except Exception:
        # The alert and immediate push are committed; queue recovery is retryable.
        return


async def generate_ai_analysis_job(ctx: dict, alert_id: str) -> None:
    async with SessionLocal() as db:
        alert = await db.get(
            Alert,
            uuid.UUID(alert_id),
            options=[selectinload(Alert.analysis), selectinload(Alert.user)],
        )
        if alert is None or alert.analysis is not None or alert.live_price is None:
            return
        generated = await generate_analysis(alert, alert.live_price)
        alert.analysis = AlertAnalysis(alert_id=alert.id, **generated.model_dump())
        await db.commit()
        await send_push(
            db,
            alert.user,
            title=f"{alert.ticker} setup assessment ready",
            body=f"Setup quality: {generated.setup_quality}. Tap to review.",
            data={"alert_id": str(alert.id), "screen": "alert_detail"},
        )
        await db.commit()


async def expire_alerts(ctx: dict | None = None) -> None:
    async with SessionLocal() as db:
        await db.execute(
            update(Alert)
            .where(
                Alert.status == AlertStatus.ARMED,
                Alert.expires_at.is_not(None),
                Alert.expires_at <= datetime.now(UTC),
            )
            .values(status=AlertStatus.EXPIRED)
        )
        await db.commit()


class WorkerSettings:
    functions = [generate_ai_analysis_job]
    redis_settings = redis_settings()
    max_jobs = 20
    job_timeout = 60
