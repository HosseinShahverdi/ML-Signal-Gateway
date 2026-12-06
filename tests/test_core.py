import json
import sqlite3

import pytest

from app.core import db, security
from app.core.i18n import gregorian_to_jalali
from app.core.pipeline import Gateway, StrategyDef, parse_alert
from app.core.scoring import BANDS, band_for, final_score, score_color, should_execute
from app.core.status import EntryType, ExpiryRule, PriceMonitor, Status, TrackedSignal, r_multiple


# ---------------------------------------------------------------- scoring
def test_bands_cover_1_to_100_without_gaps():
    covered = sorted(s for b in BANDS for s in range(b.low, b.high + 1))
    assert covered == list(range(1, 101))
    assert band_for(80).key == "strong" and band_for(79).key == "good"
    assert band_for(19).key == "very_risky" and band_for(0).key == "very_risky"


def test_score_color_endpoints():
    assert score_color(1) == "#E03131"
    assert score_color(100) == "#2FB344"


def test_penalties_capped_at_15():
    bd = final_score(0.72, {"spread": -10, "news": -10, "session": -5})
    assert bd.model_score == 72 and bd.penalty_total == -15 and bd.final == 57


def test_baseline_when_no_model():
    bd = final_score(None, baseline=50)
    assert bd.baseline and bd.final == 50


def test_execution_policy_never_about_publishing():
    assert should_execute(41, 55) == (False, "below min score 55")
    assert should_execute(73, 55)[0]


# ---------------------------------------------------------------- status machine
def _sig(**kw):
    base = dict(id="s1", symbol="XAUUSD", side="buy", entry=2650.5, sl=2640.0, tp=2670.0,
                rule=ExpiryRule(max_distance_pct=0.15, max_age_s=7200))
    base.update(kw)
    return TrackedSignal(**base)


def test_waiting_to_in_trade_to_tp():
    m = PriceMonitor(clock=lambda: 0)
    events = []
    m.subscribe(lambda s, o, n, r: events.append(n))
    s = m.register(_sig(published_at=0))
    m.on_price("XAUUSD", 2652.0)          # above entry for a buy limit: waiting
    assert s.status == Status.WAITING
    m.on_price("XAUUSD", 2650.4)          # touches entry
    assert s.status == Status.IN_TRADE
    m.on_price("XAUUSD", 2670.1)
    assert s.status == Status.TP_HIT and r_multiple(s) == pytest.approx(1.86, 0.01)
    assert events == [Status.IN_TRADE, Status.TP_HIT]


def test_expires_when_price_moves_away():
    m = PriceMonitor(clock=lambda: 0)
    s = m.register(_sig(published_at=0))
    m.on_price("XAUUSD", 2656.1)          # 0.21% away > 0.15%
    assert s.status == Status.EXPIRED and "0.21% away" in s.reason


def test_tp_touched_before_entry_expires():
    m = PriceMonitor(clock=lambda: 0)
    s = m.register(_sig(published_at=0, rule=ExpiryRule(max_distance_pct=5)))
    m.on_price("XAUUSD", 2671)
    assert s.status == Status.EXPIRED and "move missed" in s.reason


def test_market_entry_outside_tolerance_expires_immediately():
    m = PriceMonitor()
    s = m.register(_sig(entry_type=EntryType.MARKET), live_price=2660.0)
    assert s.status == Status.EXPIRED


def test_candle_with_sl_and_tp_assumes_sl_first():
    m = PriceMonitor()
    s = m.register(_sig(status=Status.IN_TRADE))
    m.on_candle("XAUUSD", high=2675, low=2635)
    assert s.status == Status.SL_HIT


def test_max_age_and_cancel():
    t = {"now": 0}
    m = PriceMonitor(clock=lambda: t["now"])
    s = m.register(_sig(published_at=0, rule=ExpiryRule(max_age_s=60)))
    t["now"] = 61
    m.tick_time()
    assert s.status == Status.EXPIRED
    s2 = m.register(_sig(id="s2", published_at=61))
    m.cancel("s2")
    assert s2.status == Status.CANCELLED


def test_arbitrage_edge_expiry():
    m = PriceMonitor(clock=lambda: 0)
    s = m.register(_sig(id="a", side="buy", is_arbitrage=True,
                        rule=ExpiryRule(min_net_edge_pct=0.15, max_life_s=60), published_at=0))
    m.on_arbitrage_edge("a", 0.10)
    assert s.status == Status.EXPIRED


# ---------------------------------------------------------------- pipeline
def _gateway(published, executed, min_score=55):
    return Gateway("s3cret", {"pairs_spread_v2": StrategyDef("pairs_spread_v2", min_score=min_score)},
                   PriceMonitor(), publish=lambda a, b: published.append((a, b)),
                   execute=lambda a, b: executed.append(a))


def _body(**kw):
    d = {"secret": "s3cret", "strategy": "pairs_spread_v2", "symbol": "XAUUSD", "side": "buy",
         "price": 2650.5, "sl": 2640.0, "tp": 2670.0, "features": {"rsi": 54.2}}
    d.update(kw)
    return json.dumps(d).encode()


def test_low_score_is_published_but_not_executed():
    pub, ex = [], []
    g = _gateway(pub, ex, min_score=55)
    r = g.handle_webhook(_body())          # no model -> baseline 50 < 55
    assert r.code == 200 and len(pub) == 1 and not ex and not r.executed and "below min score" in r.reason


def test_bad_secret_duplicate_and_unknown_strategy():
    pub, ex = [], []
    g = _gateway(pub, ex, min_score=40)
    assert g.handle_webhook(_body(secret="nope")).code == 401
    assert g.handle_webhook(_body(id="x1")).code == 200
    assert g.handle_webhook(_body(id="x1")).reason.startswith("duplicate")
    assert g.handle_webhook(_body(strategy="nope")).code == 400
    assert len(pub) == 1 and len(ex) == 1


def test_parse_alert_validates_levels():
    with pytest.raises(ValueError):
        parse_alert({"strategy": "s", "symbol": "X", "side": "buy", "price": 10, "sl": 11, "tp": 12})


# ---------------------------------------------------------------- security
def test_passwords_and_codes():
    h = security.hash_password("correct horse")
    assert h.startswith("$argon2id$") and security.verify_password(h, "correct horse")
    assert not security.verify_password(h, "wrong")
    c = security.new_access_code()
    assert len(c) == 11 and c[3] == "-" and security.code_lookup_hash(c) == security.code_lookup_hash(c.lower())


def test_field_cipher_roundtrip_and_aad_binding():
    key = security.FieldCipher.generate_key()
    f = security.FieldCipher(key)
    tok = f.encrypt("api-secret", aad="exchange_connections.api_secret_enc")
    assert f.decrypt(tok, aad="exchange_connections.api_secret_enc") == b"api-secret"
    with pytest.raises(Exception):
        f.decrypt(tok, aad="other.column")
    master = security.FieldCipher.generate_key()
    assert security.unwrap_key(master, security.wrap_key(master, key)) == key


def test_jalali():
    assert gregorian_to_jalali(2026, 3, 21) == (1405, 1, 1)


# ---------------------------------------------------------------- database
@pytest.fixture()
def con():
    c = db.connect()
    db.install(c)
    return c


def test_install_counts(con):
    kinds = dict(con.execute("SELECT type, COUNT(*) FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' "
                             "GROUP BY type").fetchall())
    assert kinds["table"] == 51 and kinds["view"] == 7 and kinds["trigger"] == 11
    assert len(db.named_queries()) == 20


def test_audit_log_is_append_only(con):
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("DELETE FROM audit_log")


def test_withdraw_keys_refused(con):
    con.execute("INSERT INTO accounts (id, username, display_name, role_id, status) VALUES (5,'reza','Reza',2,'active')")
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO exchange_connections (account_id, exchange_id, api_key_enc, api_secret_enc, perm_withdraw)"
                    " VALUES (5, 1, 'k', 's', 1)")


def test_strategy_needs_style_and_test_alert(con):
    con.execute("INSERT INTO strategies (key, name, market) VALUES ('x', 'X', 'forex')")
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE strategies SET status = 'active' WHERE key = 'x'")


def test_signal_events_and_no_reopen(con):
    con.execute("INSERT INTO strategies (id, key, name, market) VALUES (1, 'x', 'X', 'forex')")
    con.execute("INSERT INTO signals (id, strategy_id, symbol, side, entry, sl, tp, model_score, score, band) "
                "VALUES ('s1', 1, 'XAUUSD', 'buy', 2650.5, 2640, 2670, 72, 73, 'good')")
    db.q(con, "Q03", id="s1", status="in_trade", reason="price reached entry", result_r=None)
    db.q(con, "Q03", id="s1", status="tp_hit", reason="tp", result_r=1.9)
    tl = [r["to_status"] for r in db.q(con, "Q04", id="s1")]
    assert tl == ["waiting_entry", "in_trade", "tp_hit"]
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE signals SET status = 'in_trade' WHERE id = 's1'")


def test_access_code_single_use(con):
    con.execute("INSERT INTO access_codes (id, code_hash, code_enc, label, role_id, max_uses, expires_at) "
                "VALUES (1, 'h', 'e', 'L', 2, 1, '2999-01-01T00:00:00Z')")
    con.execute("INSERT INTO access_code_uses (code_id) VALUES (1)")
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("INSERT INTO access_code_uses (code_id) VALUES (1)")


def test_invoice_paid_starts_subscription(con):
    con.execute("INSERT INTO accounts (id, username, display_name, role_id, status) VALUES (7,'sara','Sara',2,'active')")
    con.execute("INSERT INTO invoices (ref, account_id, plan_id, method_id, amount, pay_address, expires_at) "
                "VALUES ('INV-1', 7, 2, 1, 49, 'T9yD', '2999-01-01T00:00:00Z')")
    con.execute("UPDATE invoices SET status = 'paid' WHERE ref = 'INV-1'")
    sub = con.execute("SELECT * FROM v_active_subscription WHERE account_id = 7").fetchone()
    assert sub["plan"] == "Pro"


def test_ban_revokes_sessions(con):
    con.execute("INSERT INTO accounts (id, username, display_name, role_id, status) VALUES (8,'kian','Kian',2,'active')")
    con.execute("INSERT INTO sessions (id, account_id, token_hash, expires_at) VALUES ('t', 8, 'h', '2999-01-01')")
    db.q(con, "Q11", account_id=8, reason="chargeback")
    assert con.execute("SELECT revoked_at FROM sessions WHERE id = 't'").fetchone()[0] is not None
