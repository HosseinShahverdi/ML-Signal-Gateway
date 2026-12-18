"""Shared table-driven tracker cases. The SAME table exists in server/tests/tracker_test.php.

Python side runs app/core/status.py PriceMonitor; PHP side runs psb_decide().
"""
from __future__ import annotations
import pytest
from app.core.status import EntryType, ExpiryRule, PriceMonitor, Status, TrackedSignal, r_multiple

BASE = dict(id="s1", symbol="XAUUSD", entry=2650.5, sl=2640.0, tp=2670.0)

# name, side, entry_type, status, price, age_s, pct, atr_mult, atr, max_age_s, arb_life_s, expected, reason_part
CASES = [
    ("buy_limit_above_entry",   "buy",  "limit",  "waiting_entry", 2652.0, 0,   0.15, None, None, 7200, None, None,          ""),
    ("buy_limit_touch_entry",   "buy",  "limit",  "waiting_entry", 2650.4, 0,   0.15, None, None, 7200, None, "in_trade",    "price reached entry"),
    ("buy_in_trade_tp",         "buy",  "limit",  "in_trade",      2670.1, 0,   0.15, None, None, 7200, None, "tp_hit",      "take profit touched"),
    ("buy_in_trade_sl",         "buy",  "limit",  "in_trade",      2639.0, 0,   0.15, None, None, 7200, None, "sl_hit",      "stop loss touched"),
    ("sell_limit_below_entry",  "sell", "limit",  "waiting_entry", 2648.0, 0,   0.15, None, None, 7200, None, None,          ""),
    ("sell_limit_touch_entry",  "sell", "limit",  "waiting_entry", 2650.6, 0,   0.15, None, None, 7200, None, "in_trade",    "price reached entry"),
    ("sell_in_trade_tp",        "sell", "limit",  "in_trade",      2630.0, 0,   0.15, None, None, 7200, None, "tp_hit",      "take profit touched"),
    ("sell_in_trade_sl",        "sell", "limit",  "in_trade",      2662.0, 0,   0.15, None, None, 7200, None, "sl_hit",      "stop loss touched"),
    ("distance_expiry",         "buy",  "limit",  "waiting_entry", 2656.1, 0,   0.15, None, None, 7200, None, "expired",     "0.21% away"),
    ("tp_before_entry",         "buy",  "limit",  "waiting_entry", 2671.0, 0,   5.0,  None, None, 7200, None, "expired",     "move missed"),
    ("sl_before_entry",         "buy",  "limit",  "waiting_entry", 2639.0, 0,   5.0,  None, None, 7200, None, "expired",     "setup invalid"),
    ("age_expiry",              "buy",  "limit",  "waiting_entry", None,   121, 0.15, None, None, 60,   None, "expired",     "max age reached"),
    ("market_within_tol",       "buy",  "market", "waiting_entry", 2650.6, 0,   0.15, None, None, 7200, None, "in_trade",    "market entry within tolerance"),
    ("market_outside_tol",      "buy",  "market", "waiting_entry", 2660.0, 0,   0.15, None, None, 7200, None, "expired",     "away"),
    ("stop_entry_buy",          "buy",  "stop",   "waiting_entry", 2650.6, 0,   0.15, None, None, 7200, None, "in_trade",    "price reached entry"),
    ("arb_max_life",            "buy",  "limit",  "waiting_entry", None,   121, 0.15, None, None, 7200, 60,   "expired",     "max life 60s reached"),
    ("closed_is_untouched",     "buy",  "limit",  "tp_hit",        2639.0, 0,   0.15, None, None, 7200, None, None,          ""),
    ("atr_distance_expiry",     "buy",  "limit",  "waiting_entry", 2661.0, 0,   None, 2.0,  5.0,  7200, None, "expired",     "away"),
]


def _run(case):
    (name, side, etype, status, price, age, pct, atrm, atr, maxage, arblife, exp, reason) = case
    rule = ExpiryRule(max_distance_pct=pct, max_distance_atr=atrm, max_age_s=maxage, max_life_s=arblife)
    kw = dict(BASE)
    if side == "sell":                      # mirrored levels: SL above entry, TP below
        kw.update(sl=2661.0, tp=2631.0)
    kw.update(side=side, entry_type=EntryType(etype), rule=rule, atr=atr,
              published_at=0, status=Status(status), is_arbitrage=arblife is not None)
    sig = TrackedSignal(**kw)
    m = PriceMonitor(clock=lambda: age)
    m.register(sig) if status == "waiting_entry" and etype != "market" else None
    if etype == "market" and status == "waiting_entry":
        m._signals[sig.id] = sig
        m.register(sig, live_price=price)
    elif price is not None:
        m._signals[sig.id] = sig
        m.on_price(sig.symbol, price)
    else:
        m._signals[sig.id] = sig
        m.tick_time()
    return sig


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_tracker_cases(case):
    exp, reason = case[11], case[12]
    sig = _run(case)
    assert sig.status.value == (exp or case[3])
    if reason:
        assert reason in sig.reason


def test_r_multiple_tp_and_sl():
    tp = _run(next(c for c in CASES if c[0] == "buy_in_trade_tp"))
    sl = _run(next(c for c in CASES if c[0] == "buy_in_trade_sl"))
    assert r_multiple(tp) == pytest.approx(1.86, 0.01)
    assert r_multiple(sl) == -1.0
