from __future__ import annotations

from app.models import (
    FlowInputs,
    MacroInputs,
    Probability,
    StructureInputs,
)


def _score_macro(macro: MacroInputs) -> tuple[float, dict[str, float]]:
    score = 0.0
    breakdown: dict[str, float] = {}

    if macro.dxy_change_pct < 0:
        score += 12
        breakdown["dxy_weakness"] = 12
    else:
        score -= 12
        breakdown["dxy_strength"] = -12

    if macro.us10y_change_bps < 0:
        score += 8
        breakdown["real_yields_down"] = 8
    else:
        score -= 8
        breakdown["real_yields_up"] = -8

    if macro.oil_change_pct < 0:
        score += 4
        breakdown["oil_down"] = 4

    if macro.silver_change_pct > 0:
        score += 5
        breakdown["silver_relative_strength"] = 5

    if macro.vix_change_pct > 3:
        score -= 5
        breakdown["risk_off_noise"] = -5

    if macro.fed_hawkish_score > 65:
        score -= 10
        breakdown["fed_hawkish"] = -10

    return score, breakdown


def _score_structure(structure: StructureInputs) -> tuple[float, dict[str, float]]:
    score = 0.0
    breakdown: dict[str, float] = {}

    if structure.daily_bullish:
        score += 10
        breakdown["daily_bull"] = 10
    if structure.h4_bullish:
        score += 8
        breakdown["h4_bull"] = 8
    if structure.h1_bullish:
        score += 7
        breakdown["h1_bull"] = 7
    if structure.m15_choch_waiting:
        score -= 4
        breakdown["m15_waiting_confirmation"] = -4
    if structure.sweep_confirmed:
        score += 10
        breakdown["liquidity_sweep_confirmed"] = 10

    return score, breakdown


def _score_flow(flow: FlowInputs) -> tuple[float, dict[str, float]]:
    score = 0.0
    breakdown: dict[str, float] = {}

    if flow.delta_positive:
        score += 8
        breakdown["delta_positive"] = 8
    else:
        score -= 8
        breakdown["delta_negative"] = -8

    if flow.smt_bullish:
        score += 6
        breakdown["smt_bull"] = 6

    if flow.news_risk_high:
        score -= 7
        breakdown["news_risk_high"] = -7

    return score, breakdown


def _to_probabilities(score: float) -> Probability:
    # Clamp to a stable range, then map to bull/range/bear probabilities.
    bounded = max(-60.0, min(60.0, score))
    bull = 50 + (bounded * 0.7)
    bear = 50 - (bounded * 0.7)

    bull = max(5.0, min(90.0, bull))
    bear = max(5.0, min(90.0, bear))
    range_prob = max(5.0, 100.0 - bull - bear)

    total = bull + bear + range_prob
    return Probability(
        bull=round((bull / total) * 100, 2),
        range=round((range_prob / total) * 100, 2),
        bear=round((bear / total) * 100, 2),
    )
