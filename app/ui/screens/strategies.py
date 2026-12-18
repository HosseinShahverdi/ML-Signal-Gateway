"""Strategy list and the strategy editor (create / edit / test alert / activate / simulate signals)."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout, QLineEdit,
                               QPlainTextEdit, QRadioButton, QSpinBox)

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from .. import widgets as W
from ..tasks import run_async
from .base import MARKET_LABEL, STYLE_ICON, STYLE_LABEL, Screen, local_time

STYLES = ["scalping", "short_term", "swing", "long_term", "arbitrage"]
SOURCES = [("tradingview", "TradingView webhook", "Pine Script strategy sends alerts.\nMost common. No code upload.", "radio"),
           ("imported", "Import definition", "Load a .json strategy file\nexported from another PC.", "upload")]
VENUES = [("mt5_admin", "Admin MT5 (Forex)"), ("member_exchanges", "Members' exchanges (crypto)"),
          ("signals_only", "Signals only (no auto-trade)")]


class StrategiesScreen(Screen):
    topics = ("strategies", "models")

    def build(self):
        self.root.addLayout(W.hbox(
            W.label(tr("Strategy catalog"), "Title"), W.muted(tr("Active and visible strategies appear in the mobile app "
                                                                 "and PC clients automatically.")), "stretch",
            W.online_disabled(W.button(tr("Import definition"), "upload", on_click=self._import), self.e),
            W.button(tr("New strategy"), "plus", "Primary", lambda: self.win.go("strategy_wizard", edit_id=None))))
        card = W.Card()
        self.tbl = W.table(["Strategy", "Style", "Market", "Model", "Expiry", "Min score", "Test alert", "Visible", "Status", ""], [],
                           row_h=32)
        card.add(self.tbl)
        self.root.addWidget(card, 1)

    def refresh(self, topic):
        rows = []
        for s in self.e.strategies():
            style = W.wrap(W.hbox(W.icon_label(STYLE_ICON.get(s["style"]), W.pal().accent),
                                  W.label(tr(STYLE_LABEL.get(s["style"]))), spacing=4))
            acts = W.wrap(W.hbox(
                W.button("", "pencil", "Ghost", lambda _=False, i=s["id"]: self.win.go("strategy_wizard", edit_id=i), tr("Edit")),
                W.button("", "radio", "Ghost", lambda _=False, i=s["id"]: self._alert_json(i), tr("TradingView alert message")),
                W.button("", "download", "Ghost", lambda _=False, i=s["id"]: self._export(i), tr("Export")),
                W.button("", "trash-2", "Ghost", lambda _=False, i=s["id"]: self._delete(i), tr("Delete")), spacing=2))
            rows.append((ltr(s["name"]), style, tr(MARKET_LABEL.get(s["market"], "")), ltr(s["model"] or "-"),
                         tr("{p}% / {m} min", p=s["expiry_max_pct"], m=s["expiry_max_age_min"]), s["min_score"],
                         (tr("received") if s["test_alert_at"] else tr("not yet"), T.SUCCESS if s["test_alert_at"] else T.WARNING),
                         W.Toggle(bool(s["visible"]), lambda v, i=s["id"]: self.e.set_strategy_visible(i, v)),
                         W.Badge(s["status"].upper()), acts))
        W.fill_table(self.tbl, rows)

    def _alert_json(self, sid):
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QPlainTextEdit
        from ...core import connection as _conn
        s = next((x for x in self.e.strategies() if x["id"] == sid), None)
        if not s:
            return
        feats = []
        try:
            for m in self.e.models():
                if m.get("strategy_id") == sid and m.get("status") == "active":
                    feats = json.loads(m.get("features") or "[]")
                    break
        except Exception:
            feats = []
        wh = self.e.webhook_url() if hasattr(self.e, "webhook_url") else "-"
        secret = self.e.secret("webhook.secret") or "WEBHOOK_SECRET"
        # named Pine plots: plot(slLevel, "SL"), plot(tpLevel, "TP"), plot(rsi, "rsi") ... -> {{plot("SL")}}
        fjson = ",".join('"%s":{{plot("%s")}}' % (f, f) for f in feats)
        signal = ('{"secret":"%s","event":"signal","strategy":"%s","symbol":"{{ticker}}",'
                  '"side":"{{strategy.order.action}}","price":{{close}},"sl":{{plot("SL")}},"tp":{{plot("TP")}},'
                  '"timeframe":"{{interval}}","time":"{{time}}"' % (secret, s["key"]))
        signal += (',"features":{%s}' % fjson) if fjson else ""
        signal += '}'
        price = '{"secret":"%s","event":"price","symbol":"{{ticker}}","price":{{close}}}' % secret
        close = ('{"secret":"%s","event":"close","strategy":"%s","symbol":"{{ticker}}",'
                 '"result":"tp_hit","price":{{close}}}' % (secret, s["key"]))
        text = (tr("Webhook URL") + ": " + wh + "\n\n"
                + tr("Signal alert") + ":\n" + signal + "\n\n"
                + tr("Price alert (one per symbol, on bar close)") + ":\n" + price + "\n\n"
                + tr("Close alert") + ":\n" + close + "\n\n"
                + tr("In Pine, plot the stop and target as plots named \"SL\" and \"TP\", and each model feature as a plot with the same name. The secret is WEBHOOK_SECRET from the server config.php."))
        d = QDialog(self)
        d.setWindowTitle(tr("TradingView alert message"))
        d.setMinimumSize(720, 460)
        lay = QVBoxLayout(d)
        box = QPlainTextEdit()
        box.setReadOnly(True)
        box.setPlainText(text)
        box.setLayoutDirection(Qt.LeftToRight)
        lay.addWidget(box)
        lay.addLayout(W.hbox(W.button(tr("Copy"), "copy", "Primary",
                                      lambda: (QGuiApplication.clipboard().setText(text), self.toast(tr("Copied.")))),
                             W.button(tr("Close"), "x", "Ghost", d.accept), "stretch"))
        d.exec()

    def _export(self, sid):
        s = self.e.strategy(sid)
        fn, _ = QFileDialog.getSaveFileName(self, tr("Export"), f"{s['key']}.json", "JSON (*.json)")
        if fn:
            self.guard(self.e.export_strategy, sid, Path(fn), ok=tr("Exported."))

    def _import(self):
        fn, _ = QFileDialog.getOpenFileName(self, tr("Import definition"), "", "JSON (*.json)")
        if fn and self.guard(self.e.import_strategy, Path(fn), ok=tr("Imported as a draft.")):
            self.refresh("strategies")

    def _delete(self, sid):
        if W.confirm(self, tr("Delete"), tr("Delete this strategy? If it already has signals it is disabled and hidden "
                                            "instead, so history is kept.")):
            self.e.delete_strategy(sid)


class WizardScreen(Screen):
    topics = ("strategies",)

    def build(self):
        self.edit_id = None
        g = W.Grid([1, 3, 2])
        self.root.addWidget(g, 1)
        steps = W.Card(tr("Strategy editor"), "layers")
        self.steps_body = W.vbox(spacing=4)
        steps.add(self.steps_body, "stretch",
                  W.button(tr("Save draft"), "download", on_click=self._save_draft),
                  W.button(tr("Activate"), "check", "Primary", self._activate),
                  W.button(tr("Disable"), "pause", on_click=self._disable),
                  W.button(tr("Back to list"), "chevron-left", "Ghost", lambda: self.win.go("strategies")))
        g.add(0, steps)

        mid = W.vbox()
        basics = W.Card(tr("1 Basics"), "info")
        self.name = QLineEdit()
        self.name.textChanged.connect(self._name_changed)
        self.key = QLineEdit()
        self.key.setLayoutDirection(Qt.LeftToRight)
        self.market = QComboBox()
        self.market.addItem(tr("Forex"), "forex")
        self.market.addItem(tr("Crypto"), "crypto")
        self.style = QComboBox()
        self.style.addItem(tr("Select style (required)"), None)
        for s in STYLES:
            self.style.addItem(tr(STYLE_LABEL[s]), s)
        self.style.currentIndexChanged.connect(self._checks)
        self.tf = QLineEdit("M15")
        self.risk = QComboBox()
        for r in ("Low", "Medium", "High"):
            self.risk.addItem(tr(r), r)
        self.desc_en = QLineEdit()
        self.desc_fa = QLineEdit()
        self.desc_fa.setLayoutDirection(Qt.RightToLeft)
        basics.add(W.hbox(W.field(tr("Name"), self.name), W.field(tr("Key (used in alerts)"), self.key)),
                   W.hbox(W.field(tr("Market"), self.market), W.field(tr("Signal style"), self.style),
                          W.field(tr("Timeframe"), self.tf), W.field(tr("Risk level"), self.risk)),
                   W.hbox(W.field(tr("Description (English)"), self.desc_en), W.field(tr("Description (Persian)"), self.desc_fa)))
        mid.addWidget(basics)

        src = W.Card(tr("2 Signal source"), "radio")
        self.src_group = QButtonGroup(self)
        row = QGridLayout()
        row.setSpacing(T.GAP)
        for i, (k, t, d, ic) in enumerate(SOURCES):
            f = QFrame()
            f.setObjectName("Row")
            rb = QRadioButton(tr(t))
            rb.setProperty("key", k)
            self.src_group.addButton(rb, i)
            f.setLayout(W.vbox(W.hbox(W.icon_label(ic, W.pal().accent), rb, "stretch", spacing=4),
                               W.muted(tr(d)), spacing=2, margins=(8, 6, 8, 6)))
            row.addWidget(f, 0, i)
        self.src_group.button(0).setChecked(True)
        self.src_group.buttonClicked.connect(lambda b: b.property("key") == "imported" and self._import_into_form())
        src.add(row)
        mid.addWidget(src)

        ex = W.Card(tr("3 Expiry, entry and execution"), "hourglass")
        self.dist = QDoubleSpinBox(decimals=2, maximum=50, value=0.15, suffix=" %")
        self.atr = QDoubleSpinBox(decimals=2, maximum=20, value=0, suffix=" x ATR")
        self.atr.setSpecialValueText(tr("off"))
        self.age = QSpinBox(minimum=1, maximum=100000, value=120, suffix=" min")
        self.edge = QDoubleSpinBox(decimals=2, maximum=5, value=0.15, suffix=" %")
        self.life = QSpinBox(maximum=86400, value=60, suffix=" s")
        self.entry = W.Segmented(["market", "limit", "stop"], "limit", labels=[tr("Market order"), tr("Limit"), tr("Stop")])
        self.venue = QComboBox()
        for k, t in VENUES:
            self.venue.addItem(tr(t), k)
        self.min_score = QSpinBox(minimum=1, maximum=100, value=55)
        self.baseline = QSpinBox(minimum=1, maximum=100, value=50)
        ex.add(W.hbox(W.field(tr("Max distance from entry"), self.dist), W.field(tr("or in ATR multiples"), self.atr),
                      W.field(tr("Safety max age"), self.age)),
               W.hbox(W.field(tr("Arbitrage: min net edge"), self.edge), W.field(tr("max signal life"), self.life)),
               W.field(tr("Entry type"), self.entry),
               W.hbox(W.field(tr("Execution venue"), self.venue), W.field(tr("Min score to auto-execute"), self.min_score),
                      W.field(tr("Baseline score (no model yet)"), self.baseline)),
               W.muted(tr("Low scores are always published. The minimum score only decides auto-execution.")))
        mid.addWidget(ex)

        sim = W.Card(tr("4 Signal simulator (sends a real alert to the webhook)"), "send")
        self.sim_symbol = QLineEdit("XAUUSD")
        self.sim_side = QComboBox()
        self.sim_side.addItems(["buy", "sell"])
        self.sim_price, self.sim_sl, self.sim_tp = QLineEdit("2650.5"), QLineEdit("2640"), QLineEdit("2670")
        self.sim_feats = QLineEdit('{"rsi": 54.2, "zscore": -2.3}')
        for w in (self.sim_symbol, self.sim_price, self.sim_sl, self.sim_tp, self.sim_feats):
            w.setLayoutDirection(Qt.LeftToRight)
        sim.add(W.hbox(W.field(tr("Symbol"), self.sim_symbol), W.field(tr("Side"), self.sim_side),
                       W.field(tr("Entry"), self.sim_price), W.field("SL", self.sim_sl), W.field("TP", self.sim_tp)),
                W.field(tr("Features (JSON)"), self.sim_feats),
                W.hbox(W.button(tr("Use live price"), "activity", on_click=self._live_price),
                       W.button(tr("Send signal"), "send", "Primary", self._simulate), "stretch"),
                W.muted(tr("Use this to test the full pipeline without TradingView: scoring, publishing, Telegram, "
                           "status tracking and execution (in the current mode).")))
        mid.addWidget(sim)
        mid.addStretch(1)
        g.add(1, W.scroll(W.wrap(mid)))

        right = W.Card(tr("Alert message and checks"), "terminal")
        self.url_lbl = W.label("", "Mono", wrap_=True)
        self.url_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.alert = QPlainTextEdit()
        self.alert.setObjectName("Mono")
        self.alert.setReadOnly(True)
        self.alert.setLayoutDirection(Qt.LeftToRight)
        self.alert.setFixedHeight(200)
        right.add(W.label(tr("Webhook URL for TradingView"), "Small"), self.url_lbl, W.label(tr("Alert message"), "Small"),
                  self.alert, W.hbox(W.button(tr("Copy alert text"), "copy", on_click=self._copy),
                                     W.button(tr("Test alert"), "play", "Primary", self._test), "stretch"))
        right.add(W.label(tr("Checks"), "Title"))
        self.checks = W.vbox(spacing=3)
        right.add(self.checks)
        right.add(W.label(tr("Appears in the app as"), "Title"))
        self.preview = QFrame()
        self.preview.setObjectName("Row")
        self.preview_l = W.vbox(spacing=2, margins=(8, 6, 8, 6))
        self.preview.setLayout(self.preview_l)
        right.add(self.preview, "stretch")
        g.add(2, W.scroll(right))
        for w in (self.name, self.desc_en, self.desc_fa):
            w.textChanged.connect(self._preview)
        self.market.currentIndexChanged.connect(self._preview)
        self.style.currentIndexChanged.connect(self._preview)
        self.risk.currentIndexChanged.connect(self._preview)
        self._load(None)

    # -- data in / out -----------------------------------------------------------------
    def refresh(self, topic):
        if topic in ("show", "context") and "edit_id" in self.win.ctx:
            self._load(self.win.ctx.pop("edit_id"))
        elif topic == "strategies":
            self._checks()

    def _load(self, sid):
        self.edit_id = sid
        s = self.e.strategy(sid) if sid else None
        self._loading = True
        self.name.setText(s["name"] if s else "")
        self.key.setText(s["key"] if s else "")
        self.key.setReadOnly(bool(s))
        self.market.setCurrentIndex(max(0, self.market.findData(s["market"] if s else "forex")))
        self.style.setCurrentIndex(max(0, self.style.findData(s["style"] if s else None)))
        self.tf.setText((s["timeframe"] if s else "M15") or "")
        self.risk.setCurrentIndex(max(0, self.risk.findData((s["risk_level"] if s else "Medium") or "Medium")))
        self.desc_en.setText((s["desc_en"] if s else "") or "")
        self.desc_fa.setText((s["desc_fa"] if s else "") or "")
        self.dist.setValue(s["expiry_max_pct"] if s and s["expiry_max_pct"] is not None else 0.15)
        self.atr.setValue(s["expiry_max_atr"] or 0 if s else 0)
        self.age.setValue(s["expiry_max_age_min"] if s else 120)
        self.edge.setValue(s["arb_min_net_edge_pct"] or 0.15 if s else 0.15)
        self.life.setValue(s["arb_max_life_s"] or 60 if s else 60)
        self.entry.buttons[(s["entry_type"] if s else "limit")].setChecked(True)
        self.venue.setCurrentIndex(max(0, self.venue.findData(s["execution_venue"] if s else "mt5_admin")))
        self.min_score.setValue(s["min_score"] if s else 55)
        self.baseline.setValue(s["baseline_score"] if s else 50)
        src = s["source_type"] if s else "tradingview"
        for b in self.src_group.buttons():
            b.setChecked(b.property("key") == src)
        self._loading = False
        self._checks()
        self._preview()

    def _name_changed(self, text):
        if not self.key.isReadOnly():
            self.key.setText(re.sub(r"[^a-z0-9_]+", "_", text.lower()).strip("_")[:40])
        self._render_alert()

    def _data(self) -> dict:
        arb = self.style.currentData() == "arbitrage"
        src = next((b.property("key") for b in self.src_group.buttons() if b.isChecked()), "tradingview")
        return dict(key=self.key.text().strip(), name=self.name.text().strip(), market=self.market.currentData(),
                    style=self.style.currentData(), source_type=src, entry_type=self.entry.value(),
                    expiry_max_pct=self.dist.value() or None, expiry_max_atr=self.atr.value() or None,
                    expiry_max_age_min=self.age.value(), arb_min_net_edge_pct=self.edge.value() if arb else None,
                    arb_max_life_s=self.life.value() if arb else None, timeframe=self.tf.text().strip() or None,
                    risk_level=self.risk.currentData(), execution_venue=self.venue.currentData(),
                    min_score=self.min_score.value(), baseline_score=self.baseline.value(),
                    desc_en=self.desc_en.text().strip(), desc_fa=self.desc_fa.text().strip())

    def _save(self, quiet: bool = False) -> bool:
        r = self.guard(self.e.save_strategy, self._data(), self.edit_id)
        if r is None:
            return False
        if self.edit_id is None:
            self.edit_id = r
            self.key.setReadOnly(True)
        if not quiet:
            self.toast(tr("Saved."))
        self._checks()
        return True

    def _save_draft(self):
        self._save()

    def _activate(self):
        if not self._save(quiet=True):
            return
        if self.guard(self.e.set_strategy_status, self.edit_id, "active") is not None:
            self.toast(tr("Activated. The catalog was updated for apps and PC clients."))
            self._checks()

    def _disable(self):
        if self.edit_id:
            self.guard(self.e.set_strategy_status, self.edit_id, "disabled", ok=tr("Disabled: new alerts are rejected."))

    def _import_into_form(self):
        fn, _ = QFileDialog.getOpenFileName(self, tr("Import definition"), "", "JSON (*.json)")
        if fn:
            sid = self.guard(self.e.import_strategy, Path(fn))
            if sid:
                self._load(sid)
                self.toast(tr("Imported as a draft."))

    # -- alert text, checks, preview -------------------------------------------------------
    def _webhook_url(self) -> str:
        pub = self.e.setting("server.public_url").rstrip("/")
        return (pub or f"http://<your-public-address>:{self.e.setting('server.port', '8765')}") + "/webhook"

    def _alert_json(self, secret: str) -> str:
        return ('{\n  "secret": "%s",\n  "strategy": "%s",\n  "symbol": "{{ticker}}",\n'
                '  "side": "{{strategy.order.action}}",\n  "price": {{close}},\n'
                '  "sl": {{plot_0}}, "tp": {{plot_1}},\n  "time": "{{timenow}}",\n'
                '  "features": {"rsi": {{plot_2}}, "zscore": {{plot_3}}}\n}') % (secret, self.key.text() or "your_key")

    def _render_alert(self):
        self.url_lbl.setText(self._webhook_url())
        self.alert.setPlainText(self._alert_json("********"))

    def _copy(self):
        QGuiApplication.clipboard().setText(self._alert_json(self.e.secret("webhook.secret")))
        self.toast(tr("Alert text copied (with the real secret)."))

    def _checks(self):
        if getattr(self, "_loading", False):
            return
        self._render_alert()
        s = self.e.strategy(self.edit_id) if self.edit_id else None
        has_model = bool(s and self.e.strategy_has_active_model(s["id"]))
        items = [("Signal style set (required)", bool(self.style.currentData()), True),
                 ("Saved", bool(s), True),
                 ("Test alert received", bool(s and s["test_alert_at"]), True),
                 ("Model attached (optional: baseline score until then)", has_model, False),
                 ("Active", bool(s and s["status"] == "active"), False)]
        W.clear(self.checks)
        for text, ok, req in items:
            color = T.SUCCESS if ok else (W.pal().muted if not req else T.WARNING)
            self.checks.addWidget(W.wrap(W.hbox(W.icon_label("circle-check" if ok else "circle-x", color),
                                                W.label(tr(text)), "stretch", spacing=6)))
        W.clear(self.steps_body)
        for i, (t, done) in enumerate((("Basics", bool(self.name.text()) and bool(self.style.currentData())),
                                       ("Signal source", True), ("Expiry and execution", bool(s)),
                                       ("Test alert", bool(s and s["test_alert_at"])),
                                       ("Activate", bool(s and s["status"] == "active"))), 1):
            self.steps_body.addWidget(W.wrap(W.hbox(W.label(num(i), "Small"), W.label(tr(t), bold=done), "stretch",
                                                    W.icon_label("check", T.SUCCESS) if done else None, spacing=6)))

    def _preview(self, *_):
        W.clear(self.preview_l)
        lang_fa = self.e.setting("ui.lang") == "fa"
        desc = (self.desc_fa.text() if lang_fa else self.desc_en.text()) or self.desc_en.text()
        self.preview_l.addWidget(W.label(ltr(self.name.text() or tr("Name")), bold=True))
        self.preview_l.addWidget(W.label(f"{tr(STYLE_LABEL.get(self.style.currentData()))} / {self.market.currentText()} / "
                                         f"{tr(self.risk.currentData() + ' risk') if self.risk.currentData() else ''}", "Small"))
        self.preview_l.addWidget(W.muted(desc or tr("Add a description for members.")))
        self.preview_l.addLayout(W.hbox("stretch", W.button(tr("Follow"), kind="Primary")))

    # -- real HTTP calls to our own webhook -----------------------------------------------
    def _post(self, payload: dict, ok_msg: str):
        from ...services.server import post_local
        server = self.e.services.get("server")
        if not server or not server.running:
            self.toast(tr("The webhook server is not running (Settings > Connections)."), error=True)
            return
        port = int(self.e.setting("server.port", "8765"))

        def done(r, err):
            if err or not r or r.get("code") != 200:
                self.toast(tr("Webhook answered: {r}", r=str(err or r)), error=True)
            else:
                self.toast(ok_msg.format(**{k: r.get(k) for k in ("score", "reason", "executed")}))
            self._checks()
        run_async(lambda: post_local(port, "/webhook", payload), done)

    def _test(self):
        if not self._save(quiet=True):
            return
        self._post(dict(secret=self.e.secret("webhook.secret"), strategy=self.key.text(), symbol=self.sim_symbol.text(),
                        side=self.sim_side.currentText(), price=float(self.sim_price.text() or 0),
                        sl=float(self.sim_sl.text() or 0), tp=float(self.sim_tp.text() or 0), test=True),
                   tr("Test alert received. Mapping valid."))

    def _simulate(self):
        if not self.edit_id:
            self.toast(tr("Save the strategy first."), error=True)
            return
        try:
            feats = json.loads(self.sim_feats.text() or "{}")
            payload = dict(secret=self.e.secret("webhook.secret"), strategy=self.key.text(),
                           symbol=self.sim_symbol.text().strip().upper(), side=self.sim_side.currentText(),
                           price=float(self.sim_price.text()), sl=float(self.sim_sl.text()), tp=float(self.sim_tp.text()),
                           features=feats, time=str(time.time()))
        except ValueError as ex:
            self.toast(str(ex), error=True)
            return
        self._post(payload, tr("Signal published with score {score} ({reason})."))

    def _live_price(self):
        from ...services.feed import to_binance
        from ...services.net import get
        sym = self.sim_symbol.text().strip().upper()
        mt5 = self.e.services.get("mt5")

        def fetch():
            if to_binance(sym):
                d = get(f"https://api.binance.com/api/v3/ticker/price?symbol={to_binance(sym)}", timeout=6)
                return float(d["price"])
            if mt5 and mt5.connected():
                t = mt5.tick(sym)
                return t[0] if t else None
            raise RuntimeError(tr("No live price source for this symbol (connect MT5 for Forex)."))

        def done(p, err):
            if err or p is None:
                self.toast(str(err or tr("No price")), error=True)
                return
            buy = self.sim_side.currentText() == "buy"
            d = p * 0.004
            self.sim_price.setText(f"{p:.6g}")
            self.sim_sl.setText(f"{p - d if buy else p + d:.6g}")
            self.sim_tp.setText(f"{p + 2 * d if buy else p - 2 * d:.6g}")
        run_async(fetch, done)
