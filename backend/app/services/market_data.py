from decimal import Decimal
from urllib.parse import quote

import httpx


async def fetch_live_price(ticker: str) -> Decimal:
    symbol = quote(ticker.upper(), safe=".-")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    async with httpx.AsyncClient(timeout=8, headers={"User-Agent": "AlertCoach/1.0"}) as client:
        response = await client.get(url, params={"interval": "1m", "range": "1d"})
        response.raise_for_status()
        payload = response.json()
    result = payload["chart"]["result"][0]
    meta = result["meta"]
    price = meta.get("regularMarketPrice") or meta.get("previousClose")
    if price is None:
        raise ValueError(f"No live price returned for {ticker}")
    return Decimal(str(price))

