from fastapi import APIRouter, HTTPException

from app.dependencies import CurrentUser
from app.schemas import QuoteRead
from app.services.market_data import fetch_live_price

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/quote/{ticker}", response_model=QuoteRead)
async def quote(ticker: str, user: CurrentUser) -> QuoteRead:
    symbol = ticker.strip().upper()
    if not symbol or len(symbol) > 16:
        raise HTTPException(status_code=422, detail="invalid ticker")
    try:
        price = await fetch_live_price(symbol)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="live price is unavailable") from exc
    return QuoteRead(ticker=symbol, price=price)
