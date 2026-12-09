from __future__ import annotations

from app.models import (
    ConfluenceSignal,
    FlowInputs,
    GoldbachEntrySignal,
    GoldbachRange,
    LimitOrderPlan,
    LiquidityIntel,
    MarketStructureIntel,
    MacroInputs,
    ProbabilityEngineIntel,
    Probability,
    SetupGeneratorIntel,
    StructureInputs,
    TradeSetup,
    TradingIntelligence,
)
from app.analyzers.common import rr


def _build_confluence(macro: MacroInputs, structure: StructureInputs, flow: FlowInputs) -> list[ConfluenceSignal]:
    return [
        ConfluenceSignal(
            name="DXY pressure",
            status="bullish" if macro.dxy_change_pct < 0 else "bearish",
            note="Weak DXY supports gold; strong DXY caps upside.",
        ),
        ConfluenceSignal(
            name="Real yields",
            status="bullish" if macro.us10y_change_bps < 0 else "bearish",
            note="Falling yields usually improve gold demand.",
        ),
        ConfluenceSignal(
            name="Oil and inflation pulse",
            status="bullish" if macro.oil_change_pct < 0 else "neutral",
            note="Cooling oil can ease inflation expectations.",
        ),
        ConfluenceSignal(
            name="Structure alignment",
            status="bullish" if structure.daily_bullish and structure.h4_bullish and structure.h1_bullish else "neutral",
            note="Daily/H4/H1 agreement increases directional quality.",
        ),
        ConfluenceSignal(
            name="Order-flow delta",
            status="bullish" if flow.delta_positive else "bearish",
            note="Directional moves are healthier with positive delta.",
        ),
        ConfluenceSignal(
            name="Event risk",
            status="bearish" if flow.news_risk_high else "neutral",
            note="High-impact events can reduce setup reliability.",
        ),
    ]


def _build_limit_orders(setup: TradeSetup, goldbach_entries: list[GoldbachEntrySignal]) -> list[LimitOrderPlan]:
    if goldbach_entries:
        from_goldbach: list[LimitOrderPlan] = []
        for signal in goldbach_entries[:3]:
            from_goldbach.append(
                LimitOrderPlan(
                    label=f"Goldbach: {signal.label}",
                    side=signal.side,
                    entry=round(signal.entry, 2),
                    stop_loss=round(signal.stop_loss, 2),
                    risk_usd=round(abs(signal.entry - signal.stop_loss), 2),
                    tp1=round(signal.tp1, 2),
                    tp2=round(signal.tp2, 2),
                    tp3=round(signal.tp3, 2),
                    rr1=signal.rr1,
                    rr2=signal.rr2,
                    rr3=signal.rr3,
                    enabled=signal.score >= 55.0,
                )
            )
        return from_goldbach

    risk_unit = abs(setup.entry - setup.stop_loss)
    risk_usd = round(risk_unit, 2)

    if setup.direction == "long":
        alt_entry = round(setup.entry - 8.0, 2)
        alt_stop = round(alt_entry - 8.0, 2)
        fade_entry = round(setup.tp2 + 2.0, 2)
        fade_stop = round(fade_entry + 10.0, 2)
        fade_tp1 = round(setup.tp1, 2)
        fade_tp2 = round(setup.entry, 2)
        fade_tp3 = round(setup.stop_loss + 2.0, 2)
        side_primary = "buy"
        side_fade = "sell"
    else:
        alt_entry = round(setup.entry + 8.0, 2)
        alt_stop = round(alt_entry + 8.0, 2)
        fade_entry = round(setup.tp2 - 2.0, 2)
        fade_stop = round(fade_entry - 10.0, 2)
        fade_tp1 = round(setup.tp1, 2)
        fade_tp2 = round(setup.entry, 2)
        fade_tp3 = round(setup.stop_loss - 2.0, 2)
        side_primary = "sell"
        side_fade = "buy"

    primary = LimitOrderPlan(
        label="Primary retest",
        side=side_primary,
        entry=round(setup.entry, 2),
        stop_loss=round(setup.stop_loss, 2),
        risk_usd=risk_usd,
        tp1=round(setup.tp1, 2),
        tp2=round(setup.tp2, 2),
        tp3=round(setup.tp3, 2),
        rr1=rr(setup.entry, setup.stop_loss, setup.tp1),
        rr2=rr(setup.entry, setup.stop_loss, setup.tp2),
        rr3=rr(setup.entry, setup.stop_loss, setup.tp3),
        enabled=True,
    )

    judas = LimitOrderPlan(
        label="Deeper sweep entry",
        side=side_primary,
        entry=alt_entry,
        stop_loss=alt_stop,
        risk_usd=round(abs(alt_entry - alt_stop), 2),
        tp1=round(setup.entry, 2),
        tp2=round(setup.tp1, 2),
        tp3=round(setup.tp2, 2),
        rr1=rr(alt_entry, alt_stop, setup.entry),
        rr2=rr(alt_entry, alt_stop, setup.tp1),
        rr3=rr(alt_entry, alt_stop, setup.tp2),
        enabled=True,
    )

    fade = LimitOrderPlan(
        label="Extension fade scalp",
        side=side_fade,
        entry=fade_entry,
        stop_loss=fade_stop,
        risk_usd=round(abs(fade_entry - fade_stop), 2),
        tp1=fade_tp1,
        tp2=fade_tp2,
        tp3=fade_tp3,
        rr1=rr(fade_entry, fade_stop, fade_tp1),
        rr2=rr(fade_entry, fade_stop, fade_tp2),
        rr3=rr(fade_entry, fade_stop, fade_tp3),
        enabled=True,
    )

    return [primary, judas, fade]


def _build_trading_intelligence(
    current_price: float,
    structure: StructureInputs,
    flow: FlowInputs,
    probs: Probability,
    setup: TradeSetup,
    goldbach: GoldbachRange,
    goldbach_entries: list[GoldbachEntrySignal],
) -> TradingIntelligence:
    trend_votes = sum([structure.daily_bullish, structure.h4_bullish, structure.h1_bullish])
    alignment_score = round((trend_votes / 3.0) * 100.0, 2)

    if probs.range >= 30.0:
        regime = "range"
    elif trend_votes == 3 and probs.bull >= 50.0:
        regime = "bullish"
    elif trend_votes == 0 and probs.bear >= 50.0:
        regime = "bearish"
    else:
        regime = "transitional"

    market_structure = MarketStructureIntel(
        regime=regime,
        alignment_score=alignment_score,
        choch_state="waiting" if structure.m15_choch_waiting else "confirmed",
        sweep_state="confirmed" if structure.sweep_confirmed else "pending",
        narrative=(
            f"HTF alignment {alignment_score}% with {regime.upper()} regime. "
            f"CHoCH is {'awaiting confirmation' if structure.m15_choch_waiting else 'already confirmed'} "
            f"and liquidity sweep is {'in place' if structure.sweep_confirmed else 'still pending'}."
        ),
    )

    pool_above_points = round(max(0.0, goldbach.ext_high_plus - current_price), 2)
    pool_below_points = round(max(0.0, current_price - goldbach.ext_low_minus), 2)
    if abs(pool_above_points - pool_below_points) <= 0.25:
        nearest_side = "balanced"
    elif pool_above_points < pool_below_points:
        nearest_side = "above"
    else:
        nearest_side = "below"

    liquidity = LiquidityIntel(
        nearest_side=nearest_side,
        pool_above_points=pool_above_points,
        pool_below_points=pool_below_points,
        premium_zone=f"{goldbach.sub_high}-{goldbach.ext_high_plus}",
        discount_zone=f"{goldbach.ext_low_minus}-{goldbach.sub_low}",
        narrative=(
            f"Nearest external liquidity is {nearest_side.upper()} with "
            f"{pool_above_points} pts above and {pool_below_points} pts below. "
            "Use premium/discount thirds to frame sweep-to-expansion entries."
        ),
    )

    continuation = probs.bull if setup.direction == "long" else probs.bear
    continuation += 4.0 if flow.delta_positive else -4.0
    reversal = (probs.bear if setup.direction == "long" else probs.bull) + (6.0 if flow.news_risk_high else 2.0)
    mean_reversion = probs.range + (6.0 if structure.m15_choch_waiting else 0.0)

    continuation = max(1.0, continuation)
    reversal = max(1.0, reversal)
    mean_reversion = max(1.0, mean_reversion)
    total = continuation + reversal + mean_reversion
    continuation_n = round((continuation / total) * 100.0, 2)
    reversal_n = round((reversal / total) * 100.0, 2)
    mean_rev_n = round((mean_reversion / total) * 100.0, 2)
    top_prob = max(continuation_n, reversal_n, mean_rev_n)

    if top_prob >= 55.0:
        confidence_band = "HIGH"
    elif top_prob >= 42.0:
        confidence_band = "MED"
    else:
        confidence_band = "LOW"

    probability_engine = ProbabilityEngineIntel(
        continuation=continuation_n,
        reversal=reversal_n,
        mean_reversion=mean_rev_n,
        confidence_band=confidence_band,
        narrative=(
            f"Continuation {continuation_n}%, Reversal {reversal_n}%, Mean-reversion {mean_rev_n}%. "
            f"Confidence band is {confidence_band} given current flow and structure conditions."
        ),
    )

    primary = goldbach_entries[0] if goldbach_entries else None
    secondary = goldbach_entries[1] if len(goldbach_entries) > 1 else None

    if primary:
        primary_setup = f"{primary.side.upper()} {primary.label} @ {primary.entry}"
        trigger = (
            f"Trigger on reaction at {primary.anchor_level} with directional confirmation; "
            f"then execute toward TP2 {primary.tp2}."
        )
        invalidation = f"Invalidate on clean break through {primary.stop_loss} with no immediate reclaim."
    else:
        primary_setup = f"{setup.direction.upper()} baseline setup @ {setup.entry}"
        trigger = "Trigger after confirmation candle in setup direction."
        invalidation = f"Invalidate on stop-loss breach at {setup.stop_loss}."

    secondary_setup = (
        f"{secondary.side.upper()} {secondary.label} @ {secondary.entry}"
        if secondary
        else "No secondary setup ranked"
    )

    setup_generator = SetupGeneratorIntel(
        primary_setup=primary_setup,
        secondary_setup=secondary_setup,
        trigger=trigger,
        invalidation=invalidation,
        execution_note=(
            f"Use {setup.direction.upper()} bias with staged exits at TP1/TP2/TP3. "
            f"Current engine probability: {setup.probability}%."
        ),
    )

    structure_component = alignment_score
    liquidity_component = 100.0 - (abs(pool_above_points - pool_below_points) * 1.2)
    liquidity_component = max(20.0, min(90.0, liquidity_component))
    probability_component = max(continuation_n, reversal_n, mean_rev_n)
    setup_component = goldbach_entries[0].score if goldbach_entries else 50.0

    overall_score = round(
        (structure_component * 0.25)
        + (liquidity_component * 0.20)
        + (probability_component * 0.25)
        + (setup_component * 0.30),
        2,
    )

    no_trade_threshold = 45.0
    if overall_score < no_trade_threshold:
        trade_filter = "NO-TRADE"
        no_trade_reason = "Edge is below threshold: structure/flow/setup alignment is weak."
    elif overall_score < 60.0:
        trade_filter = "CAUTION"
        no_trade_reason = "Edge is moderate: reduce size and require extra confirmation."
    else:
        trade_filter = "ACTIVE"
        no_trade_reason = None

    return TradingIntelligence(
        market_structure=market_structure,
        liquidity=liquidity,
        probability_engine=probability_engine,
        setup_generator=setup_generator,
        overall_score=overall_score,
        trade_filter=trade_filter,
        no_trade_threshold=no_trade_threshold,
        no_trade_reason=no_trade_reason,
    )
