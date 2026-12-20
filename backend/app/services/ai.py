import json
from decimal import Decimal
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings
from app.models import Alert

settings = get_settings()


class GeneratedAnalysis(BaseModel):
    setup_quality: str = Field(pattern=r"^(strong|moderate|weak)$")
    take_trade: bool
    reasoning: str = Field(min_length=1, max_length=600)
    key_risk: str = Field(min_length=1, max_length=300)
    slippage_note: str | None = Field(default=None, max_length=300)


def _prompt(alert: Alert, live_price: Decimal) -> str:
    return f"""A trader's price alert just fired. Evaluate only the supplied pre-planned
setup. Do not invent volume, chart patterns, news, or broader-market facts. This is decision
support, not financial advice.

Ticker: {alert.ticker}
Alert price: {alert.fired_price}
Condition: {alert.trigger_condition.value} {alert.trigger_price}
Live price: {live_price}
Direction: {alert.direction.value}
Entry: {alert.entry_price}; Stop: {alert.stop_price}; Target 1R: {alert.target_price_1r};
Target 2R: {alert.target_price_2r}
Thesis: {alert.thesis}
Entry rules: {alert.rules or 'None supplied'}
Timeframe: {alert.timeframe.value}

Return JSON with exactly these fields:
{{"setup_quality":"strong|moderate|weak","take_trade":true,
"reasoning":"two short sentences grounded only in supplied values",
"key_risk":"one short sentence","slippage_note":null}}"""


async def generate_analysis(alert: Alert, live_price: Decimal) -> GeneratedAnalysis:
    if settings.gemini_api_key is None:
        return GeneratedAnalysis(
            setup_quality="moderate",
            take_trade=False,
            reasoning=(
                "AI analysis is unavailable because the server is not configured. "
                "Review your pre-committed rules before acting."
            ),
            key_risk="Do not treat an unavailable assessment as trade confirmation.",
            slippage_note=None,
        )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )
    body: dict[str, Any] = {
        "contents": [{"parts": [{"text": _prompt(alert, live_price)}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            url,
            params={"key": settings.gemini_api_key.get_secret_value()},
            json=body,
        )
        response.raise_for_status()
        raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
    return GeneratedAnalysis.model_validate(json.loads(raw))
