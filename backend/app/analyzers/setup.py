from __future__ import annotations

from app.models import (
    GoldbachEntrySignal,
    GoldbachRange,
    PriceTerrainLevel,
    TradeSetup,
)


def _build_setup(current_price: float, score: float, goldbach_entries: list[GoldbachEntrySignal] | None = None) -> TradeSetup:
    long_bias = score >= 0

    if goldbach_entries:
        preferred_side = "buy" if long_bias else "sell"
        selected = next((item for item in goldbach_entries if item.side == preferred_side), goldbach_entries[0])
        direction = "long" if selected.side == "buy" else "short"
        entry = round(selected.entry, 2)
        sl = round(selected.stop_loss, 2)
        tp1 = round(selected.tp1, 2)
        tp2 = round(selected.tp2, 2)
        tp3 = round(selected.tp3, 2)
    elif long_bias:
        entry = round(current_price - 4.0, 2)
        sl = round(entry - 8.0, 2)
        tp1 = round(entry + 12.0, 2)
        tp2 = round(entry + 24.0, 2)
        tp3 = round(entry + 36.0, 2)
        direction = "long"
    else:
        entry = round(current_price + 4.0, 2)
        sl = round(entry + 8.0, 2)
        tp1 = round(entry - 12.0, 2)
        tp2 = round(entry - 24.0, 2)
        tp3 = round(entry - 36.0, 2)
        direction = "short"

    risk = abs(entry - sl)
    reward = abs(tp2 - entry)
    rr = round(reward / risk, 2) if risk else 0.0
    probability_boost = 0.0
    if goldbach_entries:
        probability_boost = max(0.0, (goldbach_entries[0].score - 60.0) * 0.12)

    return TradeSetup(
        direction=direction,
        entry=entry,
        stop_loss=sl,
        tp1=tp1,
        tp2=tp2,
        tp3=tp3,
        rr=rr,
        probability=round(min(94.0, max(51.0, 50 + score * 0.6 + probability_boost)), 2),
    )


def _build_price_terrain(current_price: float, setup: TradeSetup, goldbach: GoldbachRange) -> list[PriceTerrainLevel]:
    band_half_width = max(0.3, goldbach.actual_range * 0.03)

    def _band(center: float) -> str:
        return f"{round(center - band_half_width, 2)}-{round(center + band_half_width, 2)}"

    return [
        PriceTerrainLevel(
            zone=_band(goldbach.ext_high_plus),
            kind="supply",
            note="Main range upper extension where distribution/fade setups often trigger.",
        ),
        PriceTerrainLevel(
            zone=_band(goldbach.sub_high),
            kind="neutral",
            note="Upper third decision area used for premium reactions.",
        ),
        PriceTerrainLevel(
            zone=_band(goldbach.eq),
            kind="neutral",
            note="Equilibrium pivot. Reclaim/reject behavior confirms continuation or fade.",
        ),
        PriceTerrainLevel(
            zone=f"{round(current_price, 2)}",
            kind="current",
            note="Live market reference for timing reactions into Goldbach anchors.",
        ),
        PriceTerrainLevel(
            zone=_band(goldbach.sub_low),
            kind="demand",
            note="Lower third discount area used for primary buy reactions.",
        ),
        PriceTerrainLevel(
            zone=_band(goldbach.ext_low_minus),
            kind="regime",
            note="Lower extension invalidation threshold for long intraday structure.",
        ),
    ]
