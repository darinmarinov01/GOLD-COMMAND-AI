from __future__ import annotations

from app.models import (
    FlowInputs,
    MacroInputs,
    Probability,
    SessionDependencyCandidate,
    SessionEvent,
    SessionDependencyScenario,
    StructureInputs,
)


def _build_sessions(flow: FlowInputs) -> list[SessionEvent]:
    ny_note = "US open can confirm direction if volume expands."
    if flow.news_risk_high:
        ny_note = "US open can be volatile due to high news risk."

    return [
        SessionEvent(
            time_label="07:30 EET",
            title="Daily report generated",
            note="Baseline scenario, levels, and risk map published.",
            importance="medium",
        ),
        SessionEvent(
            time_label="08:30 EET",
            title="London rhythm check",
            note="Validate sweep and CHoCH behavior in active flow.",
            importance="high",
        ),
        SessionEvent(
            time_label="12:30 EET",
            title="Mid-session fix",
            note="Confirm whether trend continuation or mean reversion dominates.",
            importance="medium",
        ),
        SessionEvent(
            time_label="16:30 EET",
            title="US open",
            note=ny_note,
            importance="high",
        ),
        SessionEvent(
            time_label="22:30 EET",
            title="Final hourly update",
            note="Close-of-day state before next session reset.",
            importance="low",
        ),
    ]


def _infer_session_dependency(
    structure: StructureInputs,
    flow: FlowInputs,
    macro: MacroInputs,
    probs: Probability,
    total_score: float,
) -> tuple[SessionDependencyScenario, list[SessionDependencyCandidate]]:
    trend_strength = sum([structure.daily_bullish, structure.h4_bullish, structure.h1_bullish])
    flow_conflict = (trend_strength >= 2 and not flow.delta_positive) or (trend_strength <= 1 and flow.delta_positive)

    score_map: dict[str, int] = {
        "C1": 0,
        "C2": 0,
        "C3": 0,
        "C4": 0,
        "C5": 0,
        "C6": 0,
        "C7": 1,
    }
    reasons_map: dict[str, list[str]] = {
        "C1": [],
        "C2": [],
        "C3": [],
        "C4": [],
        "C5": [],
        "C6": [],
        "C7": [],
    }

    if structure.sweep_confirmed:
        score_map["C1"] += 3
        reasons_map["C1"].append("Sweep is already confirmed")
        score_map["C5"] += 2
        reasons_map["C5"].append("Sweep condition supports raid/both-sides profile")
        score_map["C7"] += 1
        reasons_map["C7"].append("Sweep direction creates mild close bias")
    else:
        score_map["C6"] += 1
        reasons_map["C6"].append("No clean London sweep yet")

    if structure.m15_choch_waiting:
        score_map["C1"] += 2
        reasons_map["C1"].append("Waiting CHoCH stage matches manipulation phase")
        score_map["C4"] += 1
        reasons_map["C4"].append("No break confirmation increases range probability")
        score_map["C5"] += 2
        reasons_map["C5"].append("Unclear break can evolve into double-sweep")
        score_map["C6"] += 1
        reasons_map["C6"].append("Late trap behavior likely around NY open")

    if trend_strength >= 3:
        score_map["C2"] += 3
        reasons_map["C2"].append("Strong Daily/H4/H1 directional alignment")

    if abs(total_score) >= 18:
        score_map["C2"] += 2
        reasons_map["C2"].append("Momentum score supports continuation")
    if abs(total_score) >= 24:
        score_map["C3"] += 2
        reasons_map["C3"].append("Extension score is elevated")

    if flow.delta_positive:
        score_map["C2"] += 1
        reasons_map["C2"].append("Positive delta supports continuation")
    else:
        score_map["C3"] += 1
        reasons_map["C3"].append("Negative delta can signal exhaustion")

    if flow_conflict:
        score_map["C3"] += 2
        reasons_map["C3"].append("Order-flow conflicts with higher timeframe trend")
        score_map["C5"] += 2
        reasons_map["C5"].append("Conflict profile often appears in sweep/reversal days")

    if probs.range >= 26 or abs(total_score) <= 8:
        score_map["C4"] += 3
        reasons_map["C4"].append("Range probability is elevated")
    if probs.range >= 20 and abs(total_score) <= 12:
        score_map["C7"] += 2
        reasons_map["C7"].append("Bias edge is weak without stronger confirmation")

    if flow.news_risk_high:
        score_map["C6"] += 3
        reasons_map["C6"].append("High-impact news shifts manipulation into NY open")
        score_map["C3"] += 1
        reasons_map["C3"].append("News can trigger overextension then reversal")

    if macro.vix_change_pct > 2.0:
        score_map["C3"] += 1
        reasons_map["C3"].append("Risk-off volatility favors sharp reversals")

    scenarios: dict[str, tuple[str, str, str]] = {
        "C1": (
            "Classic AMD",
            "NY distribution opposite to London sweep",
            "NY AM killzone retrace into London POI/FVG",
        ),
        "C2": (
            "London Continuation",
            "Continuation bias into NY if ADR is not exhausted",
            "Continuation setup with pullback entry",
        ),
        "C3": (
            "Overextended -> NY Reversal",
            "Higher chance for reversal/redistribution in NY",
            "Fade London extreme near premium/discount HTF zone",
        ),
        "C4": (
            "Double Accumulation / Z-Day",
            "Low-quality distribution, range/scalper conditions",
            "Avoid trend chasing; favor mean-revert",
        ),
        "C5": (
            "Double-Sweep / Raid Both Sides",
            "Potential large move after second sweep + MSS",
            "Wait second raid confirmation before commit",
        ),
        "C6": (
            "Late London Trap -> NY Open Manip",
            "NY open manipulation likely before expansion",
            "Wait NY open sweep then follow expansion",
        ),
        "C7": (
            "Sweep-Direction Bias (Calibration)",
            "Only mild directional edge; needs HTF + MSS",
            "Use as filter, not standalone trigger",
        ),
    }

    best_code = max(score_map, key=score_map.get)
    best_score = score_map[best_code]

    if best_score >= 7:
        conviction = "HI"
    elif best_score >= 5:
        conviction = "MED-HI"
    elif best_score >= 3:
        conviction = "MED"
    else:
        conviction = "WEAK"

    normalized_confidence = round(min(95.0, max(45.0, 45.0 + best_score * 6.5)), 2)
    title, expected_ny, setup_hint = scenarios[best_code]
    why = reasons_map[best_code] if reasons_map[best_code] else ["Base profile selected by default calibration"]

    primary = SessionDependencyScenario(
        code=best_code,
        title=title,
        conviction=conviction,
        confidence=normalized_confidence,
        expected_ny=expected_ny,
        setup_hint=setup_hint,
        why=why,
    )

    sorted_codes = sorted(score_map.keys(), key=lambda code: score_map[code], reverse=True)
    secondary_code = sorted_codes[1] if len(sorted_codes) > 1 else None

    candidates: list[SessionDependencyCandidate] = []
    for code in ["C1", "C2", "C3", "C4", "C5", "C6", "C7"]:
        c_title, c_expected_ny, _ = scenarios[code]
        c_score = score_map[code]
        c_confidence = round(min(95.0, max(35.0, 35.0 + c_score * 7.0)), 2)
        if c_score >= 7:
            c_conviction = "HI"
        elif c_score >= 5:
            c_conviction = "MED-HI"
        elif c_score >= 3:
            c_conviction = "MED"
        else:
            c_conviction = "WEAK"

        candidates.append(
            SessionDependencyCandidate(
                code=code,
                title=c_title,
                conviction=c_conviction,
                confidence=c_confidence,
                expected_ny=c_expected_ny,
                is_active=(code == best_code),
                is_secondary=(code == secondary_code),
            )
        )

    return primary, candidates
