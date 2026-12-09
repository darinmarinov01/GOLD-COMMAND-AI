import pytest

from app.analyzers.common import rr
from app.analyzers.goldbach import _build_goldbach_entries, _build_goldbach_range
from app.analyzers.intelligence import _build_confluence, _build_limit_orders
from app.analyzers.rule_engine import generate_snapshot
from app.analyzers.scoring import _score_flow, _score_macro, _score_structure, _to_probabilities
from app.analyzers.sessions import _build_sessions, _infer_session_dependency
from app.analyzers.setup import _build_price_terrain, _build_setup
from app.models import FlowInputs, MacroInputs, StructureInputs

BULL_MACRO = MacroInputs(dxy_change_pct=-0.5, us10y_change_bps=-5, oil_change_pct=-1,
                         silver_change_pct=1, vix_change_pct=0, fed_hawkish_score=40)
BEAR_MACRO = MacroInputs(dxy_change_pct=0.5, us10y_change_bps=5, oil_change_pct=1,
                         silver_change_pct=-1, vix_change_pct=5, fed_hawkish_score=80)
BULL_STRUCT = StructureInputs(daily_bullish=True, h4_bullish=True, h1_bullish=True,
                              m15_choch_waiting=False, sweep_confirmed=True)
BEAR_STRUCT = StructureInputs(daily_bullish=False, h4_bullish=False, h1_bullish=False,
                              m15_choch_waiting=True, sweep_confirmed=False)
BULL_FLOW = FlowInputs(delta_positive=True, smt_bullish=True, news_risk_high=False)
BEAR_FLOW = FlowInputs(delta_positive=False, smt_bullish=False, news_risk_high=False)


def _range(price=2350.0, **kw):
    args = dict(current_price=price, po3_range=27.0, use_pips=False, tick_size=0.25,
                manual_range_low=0.0, manual_range_high=0.0)
    args.update(kw)
    return _build_goldbach_range(**args)


def test_rr():
    assert rr(100, 90, 120) == 2.0
    assert rr(100, 110, 80) == 2.0
    assert rr(100, 100, 120) == 0.0


def test_scores():
    assert _score_macro(BULL_MACRO)[0] == 29
    macro_bear, breakdown = _score_macro(BEAR_MACRO)
    assert macro_bear == -12 - 8 - 5 - 10 and "fed_hawkish" in breakdown
    assert _score_structure(BULL_STRUCT)[0] == 35
    assert _score_structure(BEAR_STRUCT)[0] == -4
    assert _score_flow(BULL_FLOW)[0] == 14
    assert _score_flow(FlowInputs(delta_positive=False, smt_bullish=False, news_risk_high=True))[0] == -15


@pytest.mark.parametrize("score", [-500, -30, 0, 30, 500])
def test_probabilities_sum_and_bounds(score):
    p = _to_probabilities(score)
    assert p.bull + p.range + p.bear == pytest.approx(100, abs=0.05)
    assert min(p.bull, p.range, p.bear) >= 4.0


def test_probabilities_direction():
    assert _to_probabilities(0).bull == _to_probabilities(0).bear
    assert _to_probabilities(40).bull > _to_probabilities(40).bear
    assert _to_probabilities(-40).bear > _to_probabilities(-40).bull
    assert _to_probabilities(500) == _to_probabilities(60)


def test_goldbach_range_invariants():
    g = _range()
    assert g.range_low <= 2350.0 < g.range_high
    assert g.actual_range == 27.0
    assert g.range_low < g.sub_low < g.eq < g.sub_high < g.range_high
    assert g.ext_low_minus < g.range_low and g.ext_high_plus > g.range_high
    assert g.next_range_low == g.range_high and g.prev_range_high == g.range_low


def test_goldbach_range_manual_and_pips():
    g = _range(manual_range_low=2300, manual_range_high=2340)
    assert (g.range_low, g.range_high, g.actual_range) == (2300, 2340, 40)
    # invalid manual range falls back to auto
    assert _range(manual_range_low=2340, manual_range_high=2300).actual_range == 27.0
    assert _range(po3_range=10, use_pips=True, tick_size=0.1).actual_range == 10.0


@pytest.mark.parametrize("direction,side", [("long", "buy"), ("short", "sell")])
def test_goldbach_entries(direction, side):
    entries = _build_goldbach_entries(_range(), direction, 2350.0, False)
    assert len(entries) == 3
    assert all(e.side == side for e in entries)
    scores = [e.score for e in entries]
    assert scores == sorted(scores, reverse=True)
    assert all(35 <= s <= 95 for s in scores)
    news = _build_goldbach_entries(_range(), direction, 2350.0, True)
    assert sum(e.score for e in news) <= sum(scores)


def test_setup_fallback_and_goldbach():
    long = _build_setup(2350.0, 10)
    assert long.direction == "long" and long.stop_loss < long.entry < long.tp1
    short = _build_setup(2350.0, -10)
    assert short.direction == "short" and short.tp1 < short.entry < short.stop_loss
    g = _range()
    entries = _build_goldbach_entries(g, "short", 2350.0, False)
    assert _build_setup(2350.0, -10, entries).direction == "short"
    assert _build_setup(2350.0, 10, entries).direction == "short"  # no buy entries -> first
    assert len(_build_price_terrain(2350.0, long, g)) == 6


def test_sessions():
    assert len(_build_sessions(BULL_FLOW)) == 5
    risky = FlowInputs(delta_positive=True, smt_bullish=True, news_risk_high=True)
    assert "volatile" in _build_sessions(risky)[3].note


def test_session_dependency_and_confluence():
    probs = _to_probabilities(50)
    primary, candidates = _infer_session_dependency(BULL_STRUCT, BULL_FLOW, BULL_MACRO, probs, 50)
    assert [c.code for c in candidates] == [f"C{i}" for i in range(1, 8)]
    assert [c.code for c in candidates if c.is_active] == [primary.code]
    assert sum(c.is_secondary for c in candidates) == 1
    assert len(_build_confluence(BULL_MACRO, BULL_STRUCT, BULL_FLOW)) == 6


def test_limit_orders_from_goldbach_and_fallback():
    g = _range()
    entries = _build_goldbach_entries(g, "long", 2350.0, False)
    setup = _build_setup(2350.0, 10, entries)
    assert len(_build_limit_orders(setup, entries)) >= 3
    assert _build_limit_orders(setup, [])


def _snap(macro, struct, flow, **kw):
    return generate_snapshot(2350.0, macro, struct, flow, "test", False, **kw)


def test_snapshot_bull_buy_and_news_wait():
    s = _snap(BULL_MACRO, BULL_STRUCT, BULL_FLOW)
    assert (s.bias, s.verdict) == ("bull", "buy")
    news = FlowInputs(delta_positive=True, smt_bullish=True, news_risk_high=True)
    s = _snap(BULL_MACRO, BULL_STRUCT, news)
    assert (s.bias, s.verdict) == ("bull", "wait")
    assert s.score_breakdown["news_risk_high"] == -7


def test_snapshot_bear_sell_and_news_wait():
    s = _snap(BEAR_MACRO, BEAR_STRUCT, BEAR_FLOW)
    assert (s.bias, s.verdict) == ("bear", "sell")
    news = FlowInputs(delta_positive=False, smt_bullish=False, news_risk_high=True)
    s = _snap(BEAR_MACRO, BEAR_STRUCT, news)
    assert (s.bias, s.verdict) == ("bear", "wait")


def test_snapshot_range_waits():
    macro = MacroInputs(dxy_change_pct=0.5, us10y_change_bps=5, oil_change_pct=1,
                        silver_change_pct=-1, vix_change_pct=0, fed_hawkish_score=40)
    s = _snap(macro, BULL_STRUCT.model_copy(update={"sweep_confirmed": False}),
               FlowInputs(delta_positive=False, smt_bullish=True, news_risk_high=False))
    assert (s.bias, s.verdict) == ("range", "wait")
    assert 55 <= s.confidence <= 95
