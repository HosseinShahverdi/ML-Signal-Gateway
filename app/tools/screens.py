"""QA: builds a scratch database through the REAL pipeline (webhooks, training, price ticks, accounts,
invoices...) in a temporary folder, then renders every screen to PNG. Nothing here is shown to users."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication


def _settle(ms: int = 120) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def build_scratch(eng) -> None:
    from ..core import security
    from ..core.ml import guess_roles, load_table, make_sample_dataset, train
    eng.create_account("admin", "Admin", "Admin", "admin-pass-123")
    eng.login("admin", "admin-pass-123")
    sec = eng.secret("webhook.secret")
    defs = [dict(key="pairs_spread_v2", name="Pairs Spread v2", market="forex", style="arbitrage", entry_type="limit",
                 expiry_max_pct=0.15, expiry_max_age_min=120, min_score=55, execution_venue="mt5_admin", timeframe="M15",
                 risk_level="Medium", desc_en="Statistical arbitrage on a gold/forex pair.",
                 desc_fa="آربیتراژ آماری روی یک جفت طلا/فارکس."),
            dict(key="us30_pullback", name="US30 Pullback", market="forex", style="scalping", entry_type="limit",
                 expiry_max_pct=0.2, expiry_max_age_min=60, min_score=55, execution_venue="mt5_admin", timeframe="M5"),
            dict(key="btc_momentum", name="BTC Momentum", market="crypto", style="short_term", entry_type="limit",
                 expiry_max_pct=0.6, expiry_max_age_min=240, min_score=60, execution_venue="member_exchanges", timeframe="H1")]
    for d in defs:
        sid = eng.save_strategy(d)
        eng.handle_webhook(json.dumps({"secret": sec, "strategy": d["key"], "symbol": "X", "side": "buy", "price": 2,
                                       "sl": 1, "tp": 3, "test": True}).encode())
        eng.set_strategy_status(sid, "active")
    p = make_sample_dataset(eng.dir / "datasets" / "sample_xauusd_m15.csv")
    df = load_table(p)
    roles = guess_roles(df)
    did = eng.add_dataset(p, roles, len(df), float(df["result"].mean()))
    model, rep = train(df, roles, "XGBoost")
    eng.set_model_status(eng.register_model(model, rep, did, eng.strategy("pairs_spread_v2")["id"], {}), "active")
    model2, rep2 = train(df, roles, "Random Forest")
    eng.register_model(model2, rep2, did, eng.strategy("us30_pullback")["id"], {})
    alerts = [("pairs_spread_v2", "XAUUSD", "buy", 2650.5, 2640, 2670, {"rsi": 31, "zscore": -2.6, "spread": 18, "hour": 10}),
              ("pairs_spread_v2", "XAUUSD", "sell", 2661.2, 2670.4, 2644, {"rsi": 70, "zscore": 2.4, "spread": 20, "hour": 9}),
              ("us30_pullback", "US30", "sell", 41310, 41400, 41150, {"rsi": 58}),
              ("btc_momentum", "BTCUSDT", "buy", 91200, 88900, 96000, {"rsi": 41}),
              ("pairs_spread_v2", "EURUSD", "sell", 1.0612, 1.0632, 1.0590, {"rsi": 66, "zscore": 1.9, "spread": 45}),
              ("us30_pullback", "US30", "buy", 41120, 41040, 41260, {"rsi": 44}),
              ("btc_momentum", "SOLUSDT", "buy", 182.4, 178, 190, {"rsi": 39})]
    for i, (k, sym, side, px, sl, tp, f) in enumerate(alerts):
        eng.handle_webhook(json.dumps({"secret": sec, "strategy": k, "symbol": sym, "side": side, "price": px, "sl": sl,
                                       "tp": tp, "features": f, "time": str(i)}).encode())
    for sym, prices in (("XAUUSD", [2650.4, 2671]), ("EURUSD", [1.0612, 1.0589]), ("US30", [41205]),
                        ("SOLUSDT", [182.3, 177.5]), ("BTCUSDT", [91190])):
        for px in prices:
            eng.on_price(sym, px, px)
    c = eng.generate_code("Friends batch 1", "Member", 5, 7, plan_id=1, strategies=["pairs_spread_v2"])
    eng.join_with_code(c, "reza_m", "Reza M.", "member-pass-1")
    eng.join_with_code(c, "sara_k", "Sara K.", "member-pass-2")
    eng.generate_code("VIP group", "Member", 20, 30)
    eng.create_pc_access("omid_r", 2, "2027-01-10", ["signals", "strategies"], 1)
    oid = eng.one("SELECT id FROM accounts WHERE username = 'omid_r'")["id"]
    eng.x("UPDATE accounts SET password_hash = ?, must_change_password = 0 WHERE id = ?",
          (security.hash_password("trader-pass-1"), oid))
    eng.x("UPDATE autotrade_profiles SET enabled = 1, min_score = 50 WHERE account_id = ?", (oid,))
    for k in ("pairs_spread_v2", "us30_pullback"):
        eng.x("INSERT OR IGNORE INTO plan_strategies VALUES (2, ?)", (eng.strategy(k)["id"],))
    kid = eng.create_account("kian_f", "Kian F.", "Member", "member-pass-3")
    eng.set_status(kid, "banned", "chargeback")
    for m in eng.payment_methods():
        if m["network"] in ("TRC20", "BEP20"):
            eng.save_payment_method(m["id"], True, "TQ1exampleReceivingAddress1234" if m["network"] == "TRC20"
                                    else "0x1234exampleReceivingAddress", m["min_confirmations"])
    rid = eng.one("SELECT id FROM accounts WHERE username = 'reza_m'")["id"]
    inv = eng.create_invoice(rid, 2, 1)
    eng.invoice_action(inv["ref"], "paid", "a41f0000000000000000009c0e")
    eng.create_invoice(eng.one("SELECT id FROM accounts WHERE username = 'sara_k'")["id"], 1, 2)
    eng.publish_announcement("news", "Market update", "Gold volatility is high around the Fed speech.",
                             "به‌روزرسانی بازار", "نوسان طلا بالاست.", "all", False, True, None)
    eng.publish_announcement("notice", "Maintenance 02:00 UTC", "The app may be unavailable for 10 minutes.", "", "",
                             "all", False, False, None)
    eng.save_exchange(1, enabled=1)


def capture_all(app: QApplication, out: Path, lang: str = "en", theme: str = "dark") -> int:
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="psb_qa_"))
    os.environ["PSB_DATA_DIR"] = str(tmp)
    from ..core import i18n
    from ..core.engine import Engine
    from ..services.hub import Services
    from ..services.remote import ClientData, LocalClient
    from ..ui.auth import LoginDialog
    from ..ui.shell import ADMIN_NAV, CLIENT_NAV, MainWindow, apply_appearance
    from ..ui.splash import SplashIntro

    eng = Engine(tmp)
    build_scratch(eng)
    eng.set_setting("ui.lang", lang, log=False)
    eng.set_setting("ui.theme", theme, log=False)
    apply_appearance(app, eng)
    tag = f"{lang}_{theme}"
    svc = Services(eng, admin=True)
    svc.state.update(server="listening on :8765", mt5="not configured", feed="Binance live", telegram="off",
                     payments="checked 2 open invoices, 0 paid")
    win = MainWindow(eng, svc)
    win.resize(1440, 900)
    win.show()
    _settle(300)
    keys = [k for k, _, _ in ADMIN_NAV]
    keys.insert(5, "strategy_wizard")
    for i, k in enumerate(keys, 1):
        win.go(k, **({"edit_id": eng.strategy("pairs_spread_v2")["id"]} if k == "strategy_wizard" else {}))
        _settle(150)
        win.grab().save(str(out / f"admin_{i:02d}_{k}_{tag}.png"))
    win.close()
    eng.login("omid_r", "trader-pass-1")
    svc2 = Services(eng, admin=False)
    svc2.client = ClientData(eng, LocalClient(eng))
    svc2.client._once()
    w2 = MainWindow(eng, svc2)
    w2.resize(1440, 900)
    w2.show()
    _settle(300)
    for i, (k, *_r) in enumerate(CLIENT_NAV, 1):
        if not w2.nav_buttons[k].isEnabled():
            continue
        w2.go(k)
        _settle(150)
        w2.grab().save(str(out / f"client_{i:02d}_{k}_{tag}.png"))
    w2.close()
    s = SplashIntro()
    s.show()
    for p in (0.25, 0.6, 1.0):
        s._on_intro(p)
        _settle(40)
        s.grab().save(str(out / f"intro_{int(p * 100):03d}.png"))
    s.close()
    d = LoginDialog(eng)
    d.show()
    _settle(80)
    d.grab().save(str(out / f"login_{tag}.png"))
    d.close()
    if i18n.MISSING:
        (out / f"missing_{tag}.txt").write_text("\n".join(sorted(i18n.MISSING)), encoding="utf-8")
    print(f"saved screens to {out}; missing translations: {len(i18n.MISSING)}")
    return 0
