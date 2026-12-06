"""End-to-end tests of the real back end: accounts, strategies, webhook -> signal -> status -> orders,
training registry, codes, invoices + chain matching, Telegram bot commands, remote API, HTTP server, key rotation."""
import json
import time

import pytest

from app.core.engine import AuthError, Engine
from app.services.payments import PaymentWatcher
from app.services.telegram import Telegram


@pytest.fixture()
def eng(tmp_path, monkeypatch):
    monkeypatch.setenv("PSB_DATA_DIR", str(tmp_path))
    e = Engine(tmp_path)
    e.create_account("admin", "Admin", "Admin", "admin-pass-1")
    e.login("admin", "admin-pass-1")
    return e


def _strategy(e, key="pairs", venue="mt5_admin", market="forex", min_score=40):
    sid = e.save_strategy(dict(key=key, name=key.title(), market=market, style="swing", entry_type="limit",
                               expiry_max_pct=0.15, expiry_max_age_min=120, min_score=min_score, execution_venue=venue))
    body = json.dumps({"secret": e.secret("webhook.secret"), "strategy": key, "symbol": "X", "side": "buy",
                       "price": 2, "sl": 1, "tp": 3, "test": True}).encode()
    assert e.handle_webhook(body)["code"] == 200
    e.set_strategy_status(sid, "active")
    return sid


def _alert(e, key="pairs", **kw):
    d = {"secret": e.secret("webhook.secret"), "strategy": key, "symbol": "XAUUSD", "side": "buy",
         "price": 2650.5, "sl": 2640, "tp": 2670, "time": str(time.time())}
    d.update(kw)
    return e.handle_webhook(json.dumps(d).encode())


def test_login_lockout_and_password_change(eng):
    with pytest.raises(AuthError):
        eng.login("admin", "nope")
    eng.login("admin", "admin-pass-1")
    eng.change_password("new-pass-123", "admin-pass-1")
    eng.logout()
    assert eng.login("admin", "new-pass-123").is_admin


def test_strategy_activation_requires_test_alert(eng):
    sid = eng.save_strategy(dict(key="s1", name="S1", market="forex", style="swing"))
    with pytest.raises(ValueError):
        eng.set_strategy_status(sid, "active")
    eng.save_strategy(dict(key="s1", name="S1 renamed", market="forex", style="swing"), sid)
    assert eng.strategy(sid)["name"] == "S1 renamed"
    assert eng.one("SELECT COUNT(*) n FROM strategy_versions WHERE strategy_id = ?", (sid,))["n"] == 2


def test_webhook_to_tp_with_paper_order(eng):
    _strategy(eng)
    r = _alert(eng)
    assert r["code"] == 200 and r["executed"]          # baseline 50 >= min 40, PAPER fill
    eng.on_price("XAUUSD", 2650.4)
    eng.on_price("XAUUSD", 2671)
    s = eng.signal(r["id"])
    assert s["status"] == "tp_hit" and s["result_r"] == pytest.approx(1.86, 0.01)
    o = eng.orders()[0]
    assert o["status"] == "closed" and o["mode"] == "paper"
    assert [t["to_status"] for t in eng.timeline(r["id"])] == ["waiting_entry", "in_trade", "tp_hit"]


def test_low_score_published_not_executed_and_kill_switch(eng):
    _strategy(eng, min_score=80)
    r = _alert(eng)
    assert r["code"] == 200 and not r["executed"]
    assert len(eng.signals()) == 1 and not eng.orders()
    eng.save_strategy(dict(key="pairs", name="Pairs", min_score=10), eng.strategy("pairs")["id"])
    eng.set_kill(True)
    r2 = _alert(eng, price=2651, sl=2641, tp=2671)
    assert not r2["executed"] and r2["reason"] == "kill switch on"
    assert eng.mode == "HALTED"
    eng.set_kill(False)
    assert eng.mode == "PAPER"


def test_signals_survive_restart(eng, tmp_path):
    _strategy(eng)
    r = _alert(eng)
    e2 = Engine(tmp_path)
    assert e2.monitor.get(r["id"]) is not None
    e2.on_price("XAUUSD", 2656.5)                    # 0.23% away -> expired
    assert e2.signal(r["id"])["status"] == "expired"


def test_training_registry_and_predict(eng):
    from app.core.ml import guess_roles, load_table, make_sample_dataset, train
    sid = _strategy(eng)
    p = make_sample_dataset(eng.dir / "datasets" / "s.csv", rows=1500)
    df = load_table(p)
    did = eng.add_dataset(p, guess_roles(df), len(df), 0.4)
    assert eng.datasets()[0]["id"] == did
    model, rep = train(df, guess_roles(df), "Logistic Reg.")
    mid = eng.register_model(model, rep, did, sid, {})
    assert eng.predict("pairs", {})["baseline"]
    eng.set_model_status(mid, "active")
    out = eng.predict("pairs", {"rsi": 30, "zscore": -2.5, "side": 1, "spread": 15, "hour": 10})
    assert not out["baseline"] and 1 <= out["score"] <= 100
    eng.export_model_bundle(mid, eng.dir / "exports" / "m.zip")
    eng.delete_dataset(did)
    assert not eng.datasets()


def test_access_code_join_and_user_actions(eng):
    code = eng.generate_code("batch", "Member", 1, 7, auto_approve=False)
    assert eng.join_with_code(code.lower(), "reza", "Reza", "member-pass-1") == "pending"
    with pytest.raises(ValueError):
        eng.join_with_code(code, "sara", "Sara", "member-pass-2")
    aid = eng.one("SELECT id FROM accounts WHERE username = 'reza'")["id"]
    with pytest.raises(AuthError):
        Engine(eng.dir).login("reza", "member-pass-1")
    eng.set_status(aid, "active")
    otc = eng.reset_password(aid)
    e2 = Engine(eng.dir)
    e2.login("reza", otc)
    assert e2.must_change_password()
    eng.set_status(aid, "banned", "chargeback")
    with pytest.raises(AuthError):
        Engine(eng.dir).login("reza", otc)


def test_invoice_unique_amounts_and_chain_matching(eng):
    aid = eng.create_account("sara", "Sara", "Member", "member-pass-2")
    for m in eng.payment_methods():
        eng.save_payment_method(m["id"], m["network"] == "TRC20", "TADDR" if m["network"] == "TRC20" else "", 20)
    i1 = eng.create_invoice(aid, 1, 1)
    i2 = eng.create_invoice(aid, 1, 1)
    assert i1["amount"] != i2["amount"]
    w = PaymentWatcher(eng)
    w.check({"TRC20": [{"tx": "t1", "amount": i2["amount"], "time": time.time(), "confirmations": 99}]})
    assert eng.one("SELECT status FROM invoices WHERE ref = ?", (i2["ref"],))["status"] == "paid"
    assert eng.subscription(aid)["plan_id"] == 1


def test_telegram_bot_commands(eng):
    aid = eng.create_account("omid", "Omid", "Member", "member-pass-3")
    tg = Telegram(eng)
    assert "Basic" in tg.handle_command(1, "/plans")
    assert "not linked" in tg.handle_command(1, "/status")
    code = eng.issue_login_code(aid, "new_device")
    assert "Linked" in tg.handle_command(1, f"/link {code}")
    assert "No active" in tg.handle_command(1, "/status")
    eng.save_payment_method(1, True, "TADDR", 20)
    assert "Invoice INV-" in tg.handle_command(1, "/pay 1 trc20")


def test_remote_api_respects_plan_and_restrictions(eng):
    _strategy(eng, key="pairs")
    _strategy(eng, key="other")
    code = eng.create_pc_access("trader", 2, "", ["signals"], 1)
    aid = eng.one("SELECT id FROM accounts WHERE username = 'trader'")["id"]
    eng.x("INSERT INTO plan_strategies VALUES (2, ?)", (eng.strategy("pairs")["id"],))
    r = eng.api_login("trader", code)
    assert r["must_change_password"] and eng.api_account(r["token"]) == aid
    _alert(eng, "pairs")
    _alert(eng, "other", price=2651, sl=2641, tp=2671)
    sigs = {s["strategy_id"]: s for s in eng.api_signals(aid)}
    assert not sigs[eng.strategy("pairs")["id"]]["locked"]
    assert sigs[eng.strategy("other")["id"]]["locked"] and sigs[eng.strategy("other")["id"]]["entry"] is None
    eng.set_restriction(aid, "no_pc_client", "1")
    with pytest.raises(AuthError):
        eng.api_login("trader", "whatever-pass")


def test_http_server_webhook_and_api(eng):
    from app.services.net import get, post
    from app.services.server import GatewayServer
    _strategy(eng)
    srv = GatewayServer(0, lambda fn: fn(), eng)
    srv.port = 18765
    assert srv.start()
    try:
        assert get("http://127.0.0.1:18765/health")["ok"]
        r = post("http://127.0.0.1:18765/webhook", {"secret": eng.secret("webhook.secret"), "strategy": "pairs",
                                                     "symbol": "XAUUSD", "side": "buy", "price": 2650.5, "sl": 2640, "tp": 2670})
        assert r["code"] == 200 and r["score"] == 50
        code = eng.create_pc_access("t2", None, "", ["signals"], 1)
        tok = post("http://127.0.0.1:18765/api/login", {"username": "t2", "password": code})["token"]
        me = get("http://127.0.0.1:18765/api/me", headers={"Authorization": f"Bearer {tok}"})
        assert me["account"]["username"] == "t2"
    finally:
        srv.stop()


def test_key_rotation_and_backup(eng):
    code = eng.generate_code("x", "Member", 1, 7)
    eng.set_secret("telegram.token", "123:abc")
    assert eng.rotate_keys() >= 3
    assert eng.codes()[0]["code"] == code and eng.secret("telegram.token") == "123:abc"
    e2 = Engine(eng.dir)                                   # reload with the new wrapped key
    assert e2.secret("telegram.token") == "123:abc"
    assert eng.backup().exists()
