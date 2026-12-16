"""Render + PAINT every screen offscreen against a FakeApiClient (MySQL-PDO string numbers).

Fails on any exception reaching sys.excepthook or any ERROR on the "psb" logger.
Run: QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_remote_screens.py
"""
from __future__ import annotations
import logging, os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

PERMS = ["signals.view", "signals.manage", "strategies.view", "strategies.edit", "strategies.plugin",
         "models.manage", "autotrade.mt5_pc", "autotrade.exchange", "users.manage", "codes.manage",
         "billing.manage", "billing.own", "system.risk", "system.content", "system.kill",
         "pc.panel.signals", "pc.panel.strategies", "pc.panel.models"]

STRAT = {"id": "1", "key": "default", "name": "Default feed", "market": "forex", "style": "swing",
         "source_type": "tradingview", "entry_type": "limit", "expiry_max_pct": "0.15", "expiry_max_atr": None,
         "expiry_max_age_min": "120", "arb_min_net_edge_pct": None, "arb_max_life_s": None, "timeframe": "15m",
         "holding_time": None, "risk_level": None, "execution_venue": "signals_only", "min_score": "55",
         "desc_en": "", "desc_fa": "", "visible": "1", "status": "active", "plugin_sha256": None,
         "test_alert_at": "2026-01-01 00:00:00", "baseline_score": "60", "created_at": "2026-01-01 00:00:00",
         "updated_at": "2026-01-01 00:00:00", "model": "m1"}
STRAT2 = dict(STRAT, id="2", key="swing2", name="Swing 2", model=None, status="draft")
SIGNAL = {"id": "s1", "published_at": "2026-01-01 00:00:00", "symbol": "XAUUSD", "side": "buy", "timeframe": "15m",
          "strategy": "Default feed", "style": "swing", "market": "forex", "score": "73", "band": "good",
          "band_color": "#82C91E", "status": "waiting_entry", "status_reason": None, "entry": "2650.5",
          "sl": "2640.0", "tp": "2670.0", "pinned": "0", "result_r": None, "strategy_id": "1",
          "model_score": "73", "flags": "{}", "last_price": "2651.0", "updated_at": "2026-01-01 00:00:00",
          "model": "m1", "expiry_max_pct": "0.15", "expiry_max_age_min": "120", "test_alert_at": None,
          "visible": "1", "execution": "sent_only", "note": None, "is_baseline": "1", "events": []}
SIGNAL2 = dict(SIGNAL, id="s2", symbol="EURUSD", side="sell", score="35", band="risky", status="in_trade",
               entry="1.08", sl="1.09", tp="1.06", pinned="1", updated_at="2026-01-02 00:00:00")
SIGNAL3 = dict(SIGNAL, id="s3", symbol="BTCUSDT", market="crypto", score="85", band="strong", status="tp_hit",
               result_r="2.0", updated_at="2026-01-03 00:00:00")
USER = {"id": "2", "username": "alice", "display_name": "Alice", "role": "Member", "status": "active",
        "last_seen_at": "2026-01-01 00:00:00", "plan": "Basic", "devices": "1", "exchanges": "0",
        "has_pc": "0", "restrictions": "0"}
USER2 = dict(USER, id="3", username="bob", role="PC trader", has_pc="1", status="pending")
MODEL = {"id": "1", "name": "m1", "strategy_id": "1", "module": "Logistic Regression", "status": "active",
         "auc": "0.71", "f1": "0.66", "lift_pct": "12.5", "features": "[]", "band_stats": "[]", "report": "{}",
         "dataset_id": "1", "artifact_path": None, "artifact_sha256": None, "trained_at": "2026-01-01 00:00:00",
         "strategy": "Default feed", "strategy_key": "default"}
MODEL2 = dict(MODEL, id="2", name="m2", status="shadow", auc=None, f1=None)
DATASET = {"id": "1", "strategy_id": "1", "file_name": "train.csv", "file_path": "/tmp/train.csv",
           "sha256": "x", "rows": "1000", "label_rate": "0.5", "column_roles": "{}",
           "created_at": "2026-01-01 00:00:00"}
DATASET2 = dict(DATASET, id="2", file_name="test.csv", rows="200")
PLAN = {"id": "1", "name_en": "Basic", "name_fa": "پایه", "price": "19", "currency": "USDT", "period_days": "30",
        "seats": "100", "available": "1", "available_from": "2026-12-01", "available_until": None,
        "f_mobile_signals": "1", "f_crypto_autotrade": "0", "f_pc_mt5_autotrade": "0", "f_arbitrage": "0",
        "max_exchanges": "1", "max_devices": "2", "desc_en": "", "desc_fa": "", "updated_at": "2026-01-01 00:00:00",
        "sold": "1", "state": "available"}
PLAN2 = dict(PLAN, id="2", name_en="Pro", price="49", sold="0", state="available")
EXCHANGE = {"id": "1", "name": "Binance", "markets": "spot,futures", "enabled": "1", "adapter_status": "ready",
            "docs": "[]", "docs_link": None, "passphrase_required": "0", "guide_en": "", "guide_fa": "",
            "members": "2"}
EXCHANGE2 = dict(EXCHANGE, id="2", name="Bybit", members="0", enabled="0")
INVOICE = {"id": "1", "ref": "INV-1", "account_id": "2", "plan_id": "1", "method_id": "1", "amount": "19",
           "pay_address": "T...", "status": "awaiting", "tx_hash": None, "confirmations": "0", "client": "app",
           "expires_at": "2026-01-01 00:30:00", "paid_at": None, "created_at": "2026-01-01 00:00:00",
           "username": "alice", "plan": "Basic", "asset": "USDT", "network": "TRC20", "min_confirmations": "20"}
INVOICE2 = dict(INVOICE, id="2", ref="INV-2", status="paid", paid_at="2026-01-01 00:10:00")
LEGAL = {"id": "1", "doc_key": "tos", "version": "3", "title_en": "Terms", "title_fa": "شرایط", "body_en": "x",
         "body_fa": "x", "status": "published", "require_reaccept": "1", "show_at_signup": "1",
         "effective_at": None, "published_at": "2026-01-01 00:00:00", "accepted": "2"}
LEGAL2 = dict(LEGAL, id="2", doc_key="risk", version="2", accepted="0", status="draft")
CODE = {"id": "1", "code_hash": "x", "code_enc": "", "label": "batch", "role_id": "2", "max_uses": "1",
        "used_count": "0", "expires_at": "2099-01-01 00:00:00", "auto_approve": "1", "plan_id": None,
        "strategy_keys": None, "crypto_panel": "1", "revoked_at": None, "created_at": "2026-01-01 00:00:00",
        "role": "Member"}
CODE2 = dict(CODE, id="2", label="pc", role_id="3", used_count="1", role="PC trader")
ANN = {"id": "1", "kind": "news", "title_en": "Hi", "title_fa": "سلام", "body_en": "x", "body_fa": "x",
       "audience": "all", "send_push": "0", "pinned": "0", "expires_at": None,
       "created_at": "2026-01-01 00:00:00", "reads": "0"}
ANN2 = dict(ANN, id="2", pinned="1", reads="3")
ORDER = {"id": "1", "signal_id": "s1", "account_id": "2", "venue": "mt5_pc_client", "exchange_connection_id": None,
         "mode": "paper", "symbol": "XAUUSD", "side": "buy", "volume": "0.01", "price": "2650.5",
         "status": "filled", "broker_ref": None, "attempts": "1", "result_r": "1.0", "error": None,
         "created_at": "2026-01-01 00:00:00", "updated_at": "2026-01-01 00:00:00", "username": "alice"}
ORDER2 = dict(ORDER, id="2", signal_id="s2", status="rejected", error="MT5 not connected", result_r=None)
PM = {"id": "1", "asset": "USDT", "network": "TRC20", "address": "T...", "derivation": "hd_wallet",
      "min_confirmations": "20", "enabled": "1"}
PM2 = dict(PM, id="2", network="BEP20", min_confirmations="15")
ROLE = {"id": "1", "name": "Admin", "is_system": "1"}
ROLE2 = {"id": "2", "name": "Member", "is_system": "1"}
PERM = {"key": "signals.view", "section": "signals", "name_en": "View signals", "name_fa": "مشاهده"}
PERM2 = {"key": "users.manage", "section": "users", "name_en": "Manage users", "name_fa": "مدیریت کاربران"}
AUDIT = {"id": "1", "actor": "system", "action": "install", "target": None, "detail": None, "ip": None,
         "created_at": "2026-01-01 00:00:00"}
AUDIT2 = dict(AUDIT, id="2", actor="@admin", action="login")
WEBHOOK = {"id": "1", "received_at": "2026-01-01 00:00:00", "ip": "1.2.3.4", "body": "{}", "result": "accepted"}
WEBHOOK2 = dict(WEBHOOK, id="2", result="rejected: secret")

FIX = {
    "strategies": [STRAT, STRAT2], "strategies_get": STRAT, "signals": [SIGNAL, SIGNAL2, SIGNAL3], "signal": SIGNAL,
    "signals_timeline": [{"from_status": None, "to_status": "waiting_entry", "reason": "published",
                          "created_at": "2026-01-01 00:00:00"},
                         {"from_status": "waiting_entry", "to_status": "in_trade", "reason": None,
                          "created_at": "2026-01-01 00:05:00"}],
    "signals_deliveries": [{"signal_id": "s1", "channel": "telegram", "status": "queued"},
                           {"signal_id": "s2", "channel": "app", "status": "sent"}],
    "signal_orders": [ORDER, ORDER2],
    "deliveries_export": [{"created_at": "2026-01-01 00:00:00", "symbol": "XAUUSD", "side": "buy", "score": "73",
                           "channel": "telegram", "status": "queued"},
                          {"created_at": "2026-01-01 00:01:00", "symbol": "EURUSD", "side": "sell", "score": "35",
                           "channel": "app", "status": "sent"}],
    "users": [USER, USER2], "user_get": USER,
    "user_counts": {"all": "2", "pc": "1", "active": "1", "pending": "1", "suspended": "0", "banned": "0"},
    "permission_matrix": {"roles": [ROLE, ROLE2], "perms": [PERM, PERM2],
                          "cells": [["1", "signals.view", "1"], ["2", "signals.view", "1"]]},
    "roles_list": [ROLE, ROLE2], "codes_list": [CODE, CODE2], "plans": [PLAN, PLAN2],
    "exchanges_list": [EXCHANGE, EXCHANGE2], "payment_methods_list": [PM, PM2],
    "invoices_list": [INVOICE, INVOICE2], "legal_list": [LEGAL, LEGAL2], "legal_get": LEGAL,
    "announcements_list": [ANN, ANN2], "audit_list": [AUDIT, AUDIT2],
    "models_list": [MODEL, MODEL2], "model_get": MODEL, "datasets_list": [DATASET, DATASET2], "dataset_get": DATASET,
    "orders_list": [ORDER, ORDER2], "messages_list": [], "login_attempts": [], "settings": [],
    "stats_kpis": {"wr80": "70.0", "wr_all": "55.0", "wr_low": "30.0", "signals": "12", "open": "3", "avg": "68.0"},
    "stats_equity": [{"closed_at": "2026-01-01 00:00:00", "result_r": "1.0"},
                     {"closed_at": "2026-01-02 00:00:00", "result_r": "-0.5"}],
    "stats_bands": [{"band": "strong", "low": "80", "high": "100", "win_rate": "71.4", "n": "7"},
                    {"band": "good", "low": "60", "high": "79", "win_rate": "55.0", "n": "11"}],
    "member_count": {"n": "2"}, "active_sub_count": {"n": "1"}, "pending_invoice_count": {"n": "1"},
    "revenue_30d": {"v": "19"}, "expiring_subs": [], "plan_strategies": ["1"],
    "user_subscription": {"account_id": "2", "plan_id": "1", "plan": "Basic", "ends_at": "2099-01-01 00:00:00",
                          "status": "active"},
    "user_restrictions": [], "user_key_count": {"n": "0"}, "user_autotrade": {},
    "strategy_has_active_model": {"1": "1"}, "code_label": {"label": "batch"},
    "webhook_log": [WEBHOOK, WEBHOOK2], "invoices_expire": {"ok": True, "n": "0"},
    "client_me": {"account": {"id": "2", "username": "alice", "display_name": "Alice", "role": "PC trader"},
                  "permissions": PERMS, "restrictions": [], "plan": None, "mode": "PAPER", "server_version": "",
                  "autotrade": {}, "strategies": [{"id": "1", "key": "default", "name": "Default feed",
                                                  "market": "forex", "style": "swing", "timeframe": "15m",
                                                  "model": "m1", "allowed": "1", "desc_en": "", "desc_fa": ""}]},
    "client_orders": [ORDER, ORDER2],
}


class FakeApiClient:
    def __init__(self): self.token = "t"
    def _call(self, action, payload=None, method=None):
        base = action.split("&")[0]
        if base in FIX:
            import copy
            return copy.deepcopy(FIX[base])
        return [] if base.endswith("_list") or base in ("signals", "users", "strategies") else {}
    def settings(self): return []
    def password(self, new, old=None): return {"ok": True}
    def logout(self): return {"ok": True}


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def _build(qapp, role_id, paint=True):
    from app.core.remote_engine import RemoteEngine
    from app.ui.shell import MainWindow, ADMIN_NAV, CLIENT_NAV
    eng = RemoteEngine("http://fake.invalid/api.php")
    eng.api = FakeApiClient()
    eng.apply_login({"account": {"id": 1 if role_id == 1 else 2, "username": "admin" if role_id == 1 else "alice",
                                 "display_name": "Admin" if role_id == 1 else "Alice", "role_id": role_id},
                     "permissions": PERMS, "must_change_password": 0})
    errors = []

    class H(logging.Handler):
        def emit(self, record):
            if record.levelno >= logging.ERROR:
                errors.append(record.getMessage())
    h = H()
    lg = logging.getLogger("psb")
    lg.addHandler(h); lg.setLevel(logging.WARNING)
    old_hook = sys.excepthook
    sys.excepthook = lambda t, v, tb: errors.append("%s: %s" % (t.__name__, v))
    win = MainWindow(eng, None)
    win.resize(1400, 900)
    win.show()
    qapp.processEvents()
    keys = [k for k, _, _ in ADMIN_NAV] + ["strategy_wizard"] if role_id == 1 else [k for k, _, _, _ in CLIENT_NAV]
    for key in keys:
        win.go(key)
        qapp.processEvents()
        scr = win.screen(key)
        if scr is not None:
            scr.refresh("show")
        if paint:
            win.grab()
            qapp.processEvents()
    sys.excepthook = old_hook
    lg.removeHandler(h)
    win.close()
    return errors


def test_admin_screens_paint(qapp):
    assert _build(qapp, 1) == []


def test_pc_trader_screens_paint(qapp):
    assert _build(qapp, 3) == []


def test_signals_delta_merge(qapp):
    from app.core.remote_engine import RemoteEngine
    from app.ui.screens.signals import SignalsScreen
    eng = RemoteEngine("http://fake.invalid/api.php")
    eng.api = FakeApiClient()
    eng.apply_login({"account": {"id": 1, "username": "admin", "role_id": 1}, "permissions": PERMS,
                     "must_change_password": 0})

    class Win:
        ctx = {}
        svc = None
    scr = SignalsScreen(eng, Win())
    scr.refresh("show")
    assert scr.tbl.rowCount() == 3
    changed = dict(SIGNAL2, score="90", status="tp_hit")
    from app.core.remote_engine import _norm
    scr._fetch_done([eng._augment(_norm(changed))], None)
    assert scr.tbl.rowCount() == 3
    row = next(r for r in scr.rows if r["id"] == "s2")
    assert row["score"] == 90 and row["status"] == "tp_hit"
    scr._fetch_done([], None)
    assert scr.tbl.rowCount() == 3


def test_connection_source_order_and_reset(tmp_path, monkeypatch):
    from app.core import connection as c
    monkeypatch.setenv("PSB_DATA_DIR", str(tmp_path))
    bundled = tmp_path / "bundled.json"
    bundled.write_text('{"api_url": "https://bundled.example/psb/api.php"}', encoding="utf-8")
    monkeypatch.setattr(c, "bundled_path", lambda: bundled)
    monkeypatch.delenv("PSB_API_URL", raising=False)
    assert c.source()[0] == "bundled"
    assert c.api_url() == "https://bundled.example/psb/api.php"
    c.save_api_url("https://user.example/psb")
    assert c.source()[0] == "user"
    assert c.api_url() == "https://user.example/psb/api.php"
    monkeypatch.setenv("PSB_API_URL", "https://env.example/psb/api.php")
    assert c.source()[0] == "env"
    monkeypatch.delenv("PSB_API_URL")
    out = c.reset_to_default()
    assert out == "https://bundled.example/psb/api.php"
    assert c.source()[0] == "bundled"


def test_roles_grid_shows_permission_names(qapp):
    """Every permission row in Settings > Roles must show its name (blank labels = API/screen key mismatch)."""
    from PySide6.QtWidgets import QLabel
    from app.core.remote_engine import RemoteEngine
    from app.ui.shell import MainWindow
    eng = RemoteEngine("http://fake.invalid/api.php")
    eng.api = FakeApiClient()
    eng.apply_login({"account": {"id": 1, "username": "admin", "display_name": "Admin", "role_id": 1},
                     "permissions": PERMS, "must_change_password": 0})
    win = MainWindow(eng, None)
    win.show(); win.go("roles"); qapp.processEvents()
    scr = win.screen("roles"); scr.refresh("show"); qapp.processEvents()
    texts = [l.text() for l in scr.findChildren(QLabel)]
    assert ("View signals" in texts or "مشاهده" in texts) and ("Manage users" in texts or "مدیریت کاربران" in texts)
    win.close()