from __future__ import annotations

import math

from app.models import (
    GoldbachEntrySignal,
    GoldbachRange,
)
from app.analyzers.common import rr


def _build_goldbach_range(
    current_price: float,
    po3_range: float,
    use_pips: bool,
    tick_size: float,
    manual_range_low: float,
    manual_range_high: float,
) -> GoldbachRange:
    safe_tick = max(tick_size, 0.01)
    raw_po3 = max(po3_range, safe_tick)
    actual_po3 = raw_po3 * safe_tick * 10.0 if use_pips else raw_po3
    actual_po3 = max(actual_po3, safe_tick)

    if manual_range_low > 0 and manual_range_high > manual_range_low:
        range_low = manual_range_low
        range_high = manual_range_high
        actual_po3 = manual_range_high - manual_range_low
    else:
        range_low = math.floor(current_price / actual_po3) * actual_po3
        range_high = range_low + actual_po3

    range_size = range_high - range_low
    ext_offset = range_size * 0.111
    sub_size = range_size / 3.0
    sub_high = range_high - sub_size
    sub_low = range_low + sub_size
    sub_ext_offset = sub_size * 0.111

    return GoldbachRange(
        po3_range=round(raw_po3, 5),
        actual_range=round(range_size, 5),
        tick_size=round(safe_tick, 5),
        use_pips=use_pips,
        range_low=round(range_low, 2),
        range_high=round(range_high, 2),
        eq=round(range_high - (range_size * 0.50), 2),
        ext_high_plus=round(range_high + ext_offset, 2),
        ext_high_minus=round(range_high - ext_offset, 2),
        ext_low_plus=round(range_low + ext_offset, 2),
        ext_low_minus=round(range_low - ext_offset, 2),
        sub_high=round(sub_high, 2),
        sub_low=round(sub_low, 2),
        sub_ext_high_plus=round(sub_high + sub_ext_offset, 2),
        sub_ext_high_minus=round(sub_high - sub_ext_offset, 2),
        sub_ext_low_plus=round(sub_low + sub_ext_offset, 2),
        sub_ext_low_minus=round(sub_low - sub_ext_offset, 2),
        prev_range_low=round(range_low - range_size, 2),
        prev_range_high=round(range_low, 2),
        next_range_low=round(range_high, 2),
        next_range_high=round(range_high + range_size, 2),
    )


def _build_goldbach_entries(
    goldbach: GoldbachRange,
    direction: str,
    current_price: float,
    news_risk_high: bool,
) -> list[GoldbachEntrySignal]:
    candidates: list[tuple[str, str, float, float, float, float, float, str, str, float]]
    if direction == "long":
        candidates = [
            (
                "Sub-range discount retest",
                "buy",
                goldbach.sub_low,
                goldbach.sub_ext_low_minus,
                goldbach.eq,
                goldbach.sub_high,
                goldbach.range_high,
                "sub_low",
                "Primary long trigger near discount third after rejection.",
                74.0,
            ),
            (
                "Main range extreme bid",
                "buy",
                goldbach.ext_low_plus,
                goldbach.ext_low_minus,
                goldbach.sub_low,
                goldbach.eq,
                goldbach.sub_high,
                "ext_low_plus",
                "Deeper liquidity sweep into lower extension before expansion.",
                80.0,
            ),
            (
                "EQ reclaim continuation",
                "buy",
                goldbach.eq,
                goldbach.sub_ext_low_minus,
                goldbach.sub_high,
                goldbach.range_high,
                goldbach.ext_high_plus,
                "eq",
                "Continuation setup after equilibrium reclaim.",
                68.0,
            ),
        ]
    else:
        candidates = [
            (
                "Sub-range premium retest",
                "sell",
                goldbach.sub_high,
                goldbach.sub_ext_high_plus,
                goldbach.eq,
                goldbach.sub_low,
                goldbach.range_low,
                "sub_high",
                "Primary short trigger near premium third after rejection.",
                74.0,
            ),
            (
                "Main range extreme offer",
                "sell",
                goldbach.ext_high_minus,
                goldbach.ext_high_plus,
                goldbach.sub_high,
                goldbach.eq,
                goldbach.sub_low,
                "ext_high_minus",
                "Deeper liquidity sweep into upper extension before markdown.",
                80.0,
            ),
            (
                "EQ breakdown continuation",
                "sell",
                goldbach.eq,
                goldbach.sub_ext_high_plus,
                goldbach.sub_low,
                goldbach.range_low,
                goldbach.ext_low_minus,
                "eq",
                "Continuation setup after equilibrium rejection.",
                68.0,
            ),
        ]

    signals: list[GoldbachEntrySignal] = []
    for label, side, entry, stop_loss, tp1, tp2, tp3, anchor_level, reason, base_score in candidates:
        distance_points = abs(current_price - entry)
        proximity_boost = max(0.0, 35.0 - (distance_points / goldbach.actual_range) * 40.0)
        rr2 = rr(entry, stop_loss, tp2)
        rr_boost = min(25.0, rr2 * 11.0)
        news_penalty = 7.0 if news_risk_high else 0.0
        quality = min(95.0, max(35.0, base_score + proximity_boost + rr_boost - news_penalty))

        signals.append(
            GoldbachEntrySignal(
                label=label,
                side=side,
                entry=round(entry, 2),
                stop_loss=round(stop_loss, 2),
                tp1=round(tp1, 2),
                tp2=round(tp2, 2),
                tp3=round(tp3, 2),
                rr1=rr(entry, stop_loss, tp1),
                rr2=rr2,
                rr3=rr(entry, stop_loss, tp3),
                score=round(quality, 2),
                anchor_level=anchor_level,
                reason=reason,
            )
        )

    return sorted(signals, key=lambda item: item.score, reverse=True)
