from __future__ import annotations

import asyncio
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from app.config import settings
from app.collectors.market_data import set_tradingview_fallback_price
from app.services.analysis_service import analysis_service
from app.services.economic_calendar_service import build_economic_calendar_summary

router = APIRouter(prefix="/api/v1", tags=["analysis"])


class PriceOverrideRequest(BaseModel):
    price: float = Field(..., gt=0)
    source: str = "manual_override"


class TradingViewWebhookRequest(BaseModel):
    price: float = Field(..., gt=0)
    symbol: str = "XAUUSD"
    source: str = "tradingview_webhook"
    token: Optional[str] = None
    time: Optional[str] = None


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/analysis/latest")
def analysis_latest():
    return analysis_service.latest()


@router.post("/analysis/generate")
def analysis_generate():
    return analysis_service.generate()


@router.post("/price/override")
def set_price_override(payload: PriceOverrideRequest):
    analysis_service.set_price_override(price=payload.price, source=payload.source)
    return {
        "status": "ok",
        "message": "Price override set",
        "price": round(payload.price, 2),
        "source": payload.source,
    }


@router.delete("/price/override")
def clear_price_override():
    analysis_service.clear_price_override()
    return {"status": "ok", "message": "Price override cleared"}


@router.post("/price/tradingview")
def ingest_tradingview_price(payload: TradingViewWebhookRequest):
    if settings.tradingview_webhook_secret:
        if payload.token != settings.tradingview_webhook_secret:
            return {"status": "forbidden", "message": "Invalid TradingView webhook token"}

    set_tradingview_fallback_price(
        price=payload.price,
        symbol=payload.symbol,
        source=payload.source,
        event_time_iso=payload.time,
    )
    return {
        "status": "ok",
        "message": "TradingView fallback price accepted",
        "price": round(payload.price, 5),
        "symbol": payload.symbol,
        "source": payload.source,
    }


@router.get("/providers/status")
def providers_status(probe: bool = False):
    return analysis_service.provider_status(probe=probe)


@router.get("/economic-calendar/summary")
def economic_calendar_summary():
    return build_economic_calendar_summary()


@router.websocket("/ws/providers/status")
async def providers_status_ws(websocket: WebSocket, interval_ms: int = 1500):
    await websocket.accept()
    interval_sec = max(0.5, min(interval_ms / 1000.0, 10.0))

    try:
        while True:
            status = analysis_service.provider_status(probe=True)
            await websocket.send_json(status)
            await asyncio.sleep(interval_sec)
    except WebSocketDisconnect:
        return
