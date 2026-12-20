from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.api import alerts, auth, devices, market, stats, webhooks
from app.config import get_settings
from app.worker import expire_alerts

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(expire_alerts, "interval", minutes=1, id="expire-alerts", max_instances=1)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)
    await app.state.redis.aclose()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None,
    lifespan=lifespan,
)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(auth.router)
app.include_router(alerts.router)
app.include_router(devices.router)
app.include_router(market.router)
app.include_router(stats.router)
app.include_router(webhooks.router)


@app.get("/health", tags=["operations"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
