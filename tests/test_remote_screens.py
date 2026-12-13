"""Render every screen offscreen against a FakeApiClient with PDO-style string numbers."""
from __future__ import annotations
import copy
import logging
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


PERMS = ["signals.view", "signals.manage", "strategies.view", "strategies.edit", "strategies.plugin",
         "models.manage", "autotrade.mt5_pc", "autotrade.exchange", "users.manage", "codes.manage",
         "billing.manage", "billing.own", "system.risk", "system.content", "system.kill",
         "pc.panel.signals", "pc.panel.strategies", "pc.panel.models"]

STRAT = {"id": "1", "key": "default", "name": "Default feed", "market": "forex", "style": "swing",
         "timeframe": "15m", "visible": "1", "status": "active", "baseline_score": "60",
         "test_alert_at": "2026-01-01 00:00:00", "model": "m1"}
SIGNAL = {"id": "s1", "published_at": "2026-01-01 00:00:00", "symbol": "XAUUSD", "side": "buy",
          "timeframe": "15m", "strategy": "Default feed", "style": "swing", "market": "forex",
          "score": "73", "band": "good", "band_color": "#82C91E", "status": "waiting_entry",
          "entry": "2650.5", "sl": "2640.0", "tp": "2670.0", "pinned": "0", "result_r": None,
          "strategy_id": "1", "model_score": "73", "flags": "{}", "last_price": "2651.0",
          "updated_at": "2026-01-01 00:00:00", "is_baseline": "1"}
USER = {"id": "2", "username": "alice", "display_name": "Alice", "role": "Member", "status": "active",
        "last_seen_at": "2026-01-01 00:00:00", "plan": "Basic", "devices": "1", "exchanges": "0",
        "has_pc": "0", "restrictions": "0"}
MODEL = {"id": "1", "name": "m1", "strategy_id": "1", "status": "active", "auc": "0.71", "f1": "0.66",
         "lift_pct": "12.5", "features": "[]", "band_stats": "[]", "report": "{}",
         "strategy": "Default feed", "strategy_key": "default"}
DATASET = {"id": "1", "strategy_id": "1", "file_name": "train.csv", "file_path": "/tmp/train.csv",
           "sha256": "x", "rows": "1000", "label_rate": "0.5", "column_roles": "{}",
           "created_at": "2026-01-01 00:00:00"}
PLAN = {"id": "1", "name_en": "Basic", "name_fa": "پایه", "price": "19", "currency": "USDT",
        "period_days": "30", "seats": "100", "available": "1", "sold": "1", "state": "available",
        "available_from": "2026-12-01", "available_until": None,
        "f_mobile_signals": "1", "f_crypto_autotrade": "0", "f_pc_mt5_autotrade": "0",
        "f_arbitrage": "0", "max_exchanges": "1", "max_devices": "2",
        "desc_en": "", "desc_fa": "", "updated_at": "2026-01-01 00:00:00"}
INVOICE = {"id": "1", "ref": "INV-1", "account_id": "2", "plan_id": "1", "method_id": "1", "amount": "19",
           "status": "awaiting", "confirmations": "0", "username": "alice", "plan": "Basic",
           "asset": "USDT", "network": "TRC20", "min_confirmations": "20"}

FIX = {
    "strategies": [STRAT], "strategies_get": STRAT, "signals": [SIGNAL], "signal": SIGNAL,
    "signals_timeline": [], "signals_deliveries": [], "signal_orders": [],
    "users": [USER], "user_get": USER,
    "user_counts": {"all": "1", "pc": "0", "active": "1", "pending": "0", "suspended": "0", "banned": "0"},
    "permission_matrix": {"roles": [{"id": "1", "name": "Admin", "is_system": "1"}],
                          "perms": [{"key": "signals.view", "section": "signals", "label_en": "View", "label_fa": "مشاهده"}],
                          "cells": [["1", "signals.view", "1"]]},
    "roles_list": [{"id": "1", "name": "Admin", "is_system": "1"}],
    "codes_list": [], "plans": [PLAN],
    "exchanges_list": [{"id": "1", "name": "Binance", "markets": "spot,futures", "enabled": "1",
                        "adapter_status": "ready", "docs": "[]", "docs_link": None,
                        "passphrase_required": "0", "guide_en": "", "guide_fa": "", "members": "2"}],
    "payment_methods_list": [{"id": "1", "asset": "USDT", "network": "TRC20", "address": "T...",
                              "min_confirmations": "20", "enabled": "1"}],
    "invoices_list": [INVOICE], "legal_list": [], "legal_get": {},
    "announcements_list": [], "audit_list": [], "models_list": [MODEL], "model_get": MODEL,
    "datasets_list": [DATASET], "dataset_get": DATASET, "orders_list": [],
    "messages_list": [], "settings": [],
    "stats_kpis": {"wr80": "70.0", "wr_all": "55.0", "wr_low": "30.0",
                   "signals": "12", "open": "3", "avg": "68.0"},
    "stats_equity": [], "stats_bands": [],
    "member_count": {"n": "1"}, "active_sub_count": {"n": "1"}, "pending_invoice_count": {"n": "1"},
    "revenue_30d": {"v": "19"}, "expiring_subs": [], "plan_strategies": ["1"],
    "user_subscription": {}, "user_restrictions": {}, "user_key_count": {"n": "0"}, "user_autotrade": {},
    "strategy_has_active_model": {"1": "1"}, "code_label": {"label": "batch"},
    "client_me": {"account": {"id": "2", "username": "alice", "display_name": "Alice", "role": "PC trader"},
                  "permissions": PERMS, "restrictions": {}, "plan": None, "mode": "PAPER",
                  "server_version": "", "autotrade": {},
                  "strategies": [{"id": "1", "key": "default", "name": "Default feed", "market": "forex",
                                  "style": "swing", "timeframe": "15m", "model": "m1", "allowed": "1",
                                  "desc_en": "", "desc_fa": ""}]},
    "client_orders": [],
}


class FakeApiClient:
    def __init__(self):
        self.token = "t"

    def _call(self, action, payload=None, method=None):
        base = action.split("&")[0]
        return copy.deepcopy(FIX.get(base, [] if base.endswith("_list") else {}))

    def settings(self):
        return []

    def password(self, new, old=None):
        return {"ok": True}

    def logout(self):
        return {"ok": True}


def test_admin_and_pc_screens():
    pytest = __import__("pytest")
    qapp = pytest.importorskip("PySide6.QtWidgets").QApplication.instance()
    if qapp is None:
        qapp = pytest.importorskip("PySide6.QtWidgets").QApplication([])

    from app.core.remote_engine import RemoteEngine
    from app.ui.shell import MainWindow, ADMIN_NAV, CLIENT_NAV

    for role_id, nav in ((1, ADMIN_NAV), (3, CLIENT_NAV)):
        eng = RemoteEngine("http://fake.invalid/api.php")
        eng.api = FakeApiClient()
        eng.apply_login({"account": {"id": 1 if role_id == 1 else 2,
                                     "username": "admin" if role_id == 1 else "alice",
                                     "display_name": "Admin" if role_id == 1 else "Alice",
                                     "role_id": role_id},
                         "permissions": PERMS, "must_change_password": 0})
        errors = []

        class H(logging.Handler):
            def emit(self, record):
                if record.levelno >= logging.ERROR:
                    errors.append(record.getMessage())

        h = H()
        lg = logging.getLogger("psb")
        lg.addHandler(h)
        win = MainWindow(eng, None)
        keys = [k for k, _, _ in nav] if role_id == 1 else [k for k, _, _, _ in nav]
        for key in keys:
            win.go(key)
            scr = win.screen(key)
            if scr is not None:
                scr.refresh("show")
        lg.removeHandler(h)
        win.close()
        assert errors == []
