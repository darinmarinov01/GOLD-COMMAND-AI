from __future__ import annotations

from datetime import datetime, timezone

from app.models import (
    AnalysisSnapshot,
    FlowInputs,
    MacroInputs,
    StructureInputs,
)
from app.analyzers.scoring import _score_macro, _score_structure, _score_flow, _to_probabilities
from app.analyzers.goldbach import _build_goldbach_range, _build_goldbach_entries
from app.analyzers.setup import _build_setup, _build_price_terrain
from app.analyzers.sessions import _build_sessions, _infer_session_dependency
from app.analyzers.intelligence import _build_confluence, _build_limit_orders, _build_trading_intelligence


def generate_snapshot(
    current_price: float,
    macro: MacroInputs,
    structure: StructureInputs,
    flow: FlowInputs,
    price_source: str,
    price_live: bool,
    goldbach_po3_range: float = 27.0,
    goldbach_use_pips: bool = False,
    goldbach_tick_size: float = 0.25,
    goldbach_manual_range_low: float = 0.0,
    goldbach_manual_range_high: float = 0.0,
) -> AnalysisSnapshot:
    macro_score, macro_breakdown = _score_macro(macro)
    structure_score, structure_breakdown = _score_structure(structure)
    flow_score, flow_breakdown = _score_flow(flow)

    total_score = macro_score + structure_score + flow_score
    probs = _to_probabilities(total_score)
    confidence = round(min(95.0, max(55.0, 60 + abs(total_score) * 0.45)), 2)

    if probs.bull >= 60:
        bias = "bull"
        verdict = "buy" if not flow.news_risk_high else "wait"
    elif probs.bear >= 60:
        bias = "bear"
        verdict = "sell" if not flow.news_risk_high else "wait"
    else:
        bias = "range"
        verdict = "wait"

    baseline_direction = "long" if total_score >= 0 else "short"
    goldbach_range = _build_goldbach_range(
        current_price=current_price,
        po3_range=goldbach_po3_range,
        use_pips=goldbach_use_pips,
        tick_size=goldbach_tick_size,
        manual_range_low=goldbach_manual_range_low,
        manual_range_high=goldbach_manual_range_high,
    )
    goldbach_entries = _build_goldbach_entries(
        goldbach=goldbach_range,
        direction=baseline_direction,
        current_price=current_price,
        news_risk_high=flow.news_risk_high,
    )

    setup = _build_setup(current_price, total_score, goldbach_entries=goldbach_entries)

    summary = (
        f"Bias {bias.upper()} with confidence {confidence}%. "
        f"Macro+Structure+Flow score is {round(total_score, 2)}. "
        f"Primary action: {verdict.upper()}."
    )

    breakdown: dict[str, float] = {
        **macro_breakdown,
        **structure_breakdown,
        **flow_breakdown,
        "total_score": round(total_score, 2),
        "goldbach_top_entry_score": round(goldbach_entries[0].score, 2) if goldbach_entries else 0.0,
    }

    terrain = _build_price_terrain(current_price, setup, goldbach_range)
    sessions = _build_sessions(flow)
    session_dependency, session_dependency_candidates = _infer_session_dependency(
        structure=structure,
        flow=flow,
        macro=macro,
        probs=probs,
        total_score=total_score,
    )
    confluence = _build_confluence(macro, structure, flow)
    limit_orders = _build_limit_orders(setup, goldbach_entries)
    trading_intelligence = _build_trading_intelligence(
        current_price=current_price,
        structure=structure,
        flow=flow,
        probs=probs,
        setup=setup,
        goldbach=goldbach_range,
        goldbach_entries=goldbach_entries,
    )

    return AnalysisSnapshot(
        generated_at=datetime.now(timezone.utc),
        current_price=current_price,
        price_source=price_source,
        price_live=price_live,
        bias=bias,
        confidence=confidence,
        verdict=verdict,
        probabilities=probs,
        setup=setup,
        executive_summary=summary,
        score_breakdown=breakdown,
        price_terrain=terrain,
        sessions=sessions,
        session_dependency=session_dependency,
        session_dependency_candidates=session_dependency_candidates,
        goldbach_range=goldbach_range,
        goldbach_entries=goldbach_entries,
        trading_intelligence=trading_intelligence,
        confluence=confluence,
        limit_orders=limit_orders,
    )
