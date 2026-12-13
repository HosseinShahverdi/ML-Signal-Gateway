"""Restricted PC client (PC trader): own MT5, own auto-trade settings, only allowed panels.
Data comes from the admin's PSB server (or the local database when signed in on the admin PC)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QLineEdit, QSlider, QSpinBox

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from .. import widgets as W
from ..tasks import run_async
from .base import STYLE_ICON, STYLE_LABEL, MARKET_LABEL, Screen, local_time, status_of


def _data(win):
    """ClientData of this window (created on demand for the admin's preview)."""
    svc = win.svc
    if svc is not None and getattr(svc, "client", None) is not None:
        return svc.client
    if not hasattr(win, "_preview_data"):
        from ...core.remote_engine import RemoteEngine
        from ...services.remote import ApiClientAdapter, ClientData, LocalClient
        api = ApiClientAdapter(win.eng) if isinstance(win.eng, RemoteEngine) else LocalClient(win.eng)
        win._preview_data = ClientData(win.eng, api)
        win._preview_data.start()
    return win._preview_data


class _ClientScreen(Screen):
    def build(self):
        self.data = _data(self.win)
        self.data.updated.connect(self._updated)
        self.build_ui()

    def build_ui(self):
        pass

    def _updated(self):
        if self.isVisible():
            self.refresh("data")

    def status_line(self) -> str:
        d = self.data
        return tr("Server error: {e}", e=d.last_error) if d.last_error else tr("Connected - mode {m}", m=tr(d.me.get("mode", "-")))


class ClientAutoTradeScreen(_ClientScreen):
    def build_ui(self):
        e = self.e
        g = W.Grid([2, 3])
        self.root.addWidget(g, 1)
        mt5 = W.Card(tr("MT5 terminal (this PC)"), "monitor")
        self.mt5_info = W.vbox(spacing=3)
        self.path, self.login, self.server = (QLineEdit(e.setting("mt5.path")), QLineEdit(e.setting("mt5.login")),
                                              QLineEdit(e.setting("mt5.server")))
        self.pw = QLineEdit()
        self.pw.setEchoMode(QLineEdit.Password)
        self.pw.setPlaceholderText(tr("unchanged") if e.secret("mt5.password") else "")
        for w in (self.path, self.login, self.server, self.pw):
            w.setLayoutDirection(Qt.LeftToRight)
        self.path.setPlaceholderText(tr("terminal64.exe path (optional)"))
        mt5.add(self.mt5_info, W.kv_grid([("Terminal path", self.path), ("Login", self.login), ("Server", self.server),
                                          ("Password", self.pw)], key_w=90),
                W.hbox(W.button(tr("Save and connect"), "refresh-cw", on_click=self._connect), "stretch"),
                W.muted(tr("Your MT5 login and password are stored encrypted on this PC only.")))
        at = W.Card(tr("Auto-trade"), "zap")
        self.on = W.Toggle(False)
        self.risk = QDoubleSpinBox(decimals=1, minimum=0.1, maximum=10.0, value=1.0, suffix=" %")
        self.max_open = QSpinBox(minimum=1, maximum=50, value=3)
        self.lot = QDoubleSpinBox(decimals=2, minimum=0.01, maximum=100, value=float(e.setting("client.lot", "0.01") or 0.01))
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(1, 100)
        self.slider_lbl = W.label("", "Value")
        self.slider.valueChanged.connect(lambda v: self.slider_lbl.setText(f"{num(v)}+"))
        self.pause_btn = W.button(tr("Pause auto-trade"), "pause", on_click=self._pause)
        at.add(W.hbox(W.label(tr("Trade signals on my MT5")), "stretch", self.on),
               W.hbox(W.field(tr("Risk per trade"), self.risk), W.field(tr("Max open trades"), self.max_open),
                      W.field(tr("Lot size"), self.lot)),
               W.field(tr("Only trade signals with score of"), W.hbox(self.slider, self.slider_lbl)),
               W.hbox(self.pause_btn, W.button(tr("Save"), "download", "Primary", self._save), "stretch"),
               W.muted(tr("The admin's risk cap and plan limits always apply.")))
        self.allowed = W.Card(tr("Allowed strategies"), "layers", W.label(tr("by plan and admin"), "Muted"))
        self.allowed_body = W.vbox(spacing=3)
        self.allowed.add(self.allowed_body)
        g.add(0, mt5, at, self.allowed, "stretch")
        feed = W.Card(tr("Signals and my executions"), "radio")
        self.state = W.label("", "Small")
        self.tbl = W.table(["Time", "Symbol", "Side", "Type", "Score", "Status", "My MT5", "Lot", "Result"], [])
        feed.add(self.state, self.tbl, W.muted(tr("Orders use your own MT5 terminal and risk settings. The admin cannot see "
                                                   "your MT5 password or place orders on your account.")))
        g.add(1, feed)
        self._loaded = False

    def refresh(self, topic):
        d = self.data
        mt5 = self.e.services.get("mt5")
        W.clear(self.mt5_info)
        acc = mt5.account() if mt5 and mt5.connected() else None
        if acc:
            self.mt5_info.addWidget(W.kv_grid([("Broker", acc["broker"]), ("Server", acc["server"]),
                                               ("Account", f"{acc['login']} ({acc['type']})"),
                                               ("Balance (local only)", f"{acc['balance']:,.2f} {acc['currency']}")], key_w=90))
        else:
            self.mt5_info.addWidget(W.label(tr("MT5 not connected on this PC."), color=T.WARNING))
        prof = d.me.get("autotrade") or {}
        if prof and not self._loaded:
            self._loaded = True
            self.on.setChecked(bool(prof.get("enabled")))
            self.risk.setValue(float(prof.get("risk_pct", 1)))
            self.max_open.setValue(int(prof.get("max_open_trades", 3)))
            self.slider.setValue(int(prof.get("min_score", 60)))
        self.slider_lbl.setText(f"{num(self.slider.value())}+")
        self.pause_btn.setText(tr("Resume auto-trade") if prof.get("paused") else tr("Pause auto-trade"))
        W.clear(self.allowed_body)
        for s in d.me.get("strategies", []):
            ok = s["allowed"]
            self.allowed_body.addWidget(W.wrap(W.hbox(
                W.icon_label("circle-check" if ok else "lock", T.SUCCESS if ok else W.pal().border),
                W.label(ltr(s["name"]), color=None if ok else W.pal().muted),
                W.label(tr(MARKET_LABEL.get(s["market"], "")) if ok else tr("not in your plan"), "Small"), "stretch", spacing=6)))
        if not d.me.get("strategies"):
            self.allowed_body.addWidget(W.label(tr("No strategies yet."), "Small"))
        self.state.setText(self.status_line())
        by_sig = {o["signal_id"]: o for o in d.orders}
        rows = []
        for s in d.signals:
            o = by_sig.get(s["id"])
            mine = (tr(o["status"].capitalize()) + (f" ({o['error'][:30]})" if o.get("error") else "")) if o else (
                tr("Locked") if s.get("locked") else tr("Skipped (score < {m})", m=self.slider.value())
                if s["score"] < self.slider.value() else "-")
            r = s.get("result_r")
            rows.append((local_time(s["published_at"]), ltr(s["symbol"]), tr(s["side"].upper()), tr(STYLE_LABEL.get(s["style"])),
                         W.ScoreChip(s["score"]), W.StatusChip(status_of(s["status"])), mine,
                         o["volume"] if o else "-", (f"{r:+.1f}R" if r is not None else "-",
                                                    T.SUCCESS if r and r > 0 else T.DANGER if r else None)))
        W.fill_table(self.tbl, rows)

    def _save(self, paused=None):
        e = self.e
        e.set_setting("client.lot", self.lot.value(), log=False)
        prof = self.data.me.get("autotrade") or {}
        data = {"enabled": self.on.isChecked(), "risk_pct": self.risk.value(), "max_open_trades": self.max_open.value(),
                "min_score": self.slider.value(), "paused": prof.get("paused", 0) if paused is None else paused}
        run_async(lambda: self.data.api.save_autotrade(data),
                  lambda _r, err: (self.toast(str(err) if err else tr("Saved."), error=bool(err)), self.data.refresh_now()))

    def _pause(self):
        prof = self.data.me.get("autotrade") or {}
        self._save(paused=0 if prof.get("paused") else 1)

    def _connect(self):
        e = self.e
        e.set_setting("mt5.path", self.path.text().strip(), log=False)
        e.set_setting("mt5.login", self.login.text().strip(), log=False)
        e.set_setting("mt5.server", self.server.text().strip(), log=False)
        if self.pw.text():
            e.set_secret("mt5.password", self.pw.text())
            self.pw.clear()
        mt5 = e.services.get("mt5")
        if mt5:
            ok, msg = mt5.connect()
            self.toast(msg, error=not ok)
            if self.win.svc:
                self.win.svc._set("mt5", msg)
        self.refresh("data")


class ClientSignalsScreen(_ClientScreen):
    def build_ui(self):
        c = W.Card(tr("Signals"), "radio", W.label(tr("read only"), "Muted"))
        self.state = W.label("", "Small")
        self.tbl = W.table(["Time", "Symbol", "Side", "Type", "Score", "Status", "Entry", "SL", "TP", "Note"], [])
        c.add(self.state, self.tbl)
        self.root.addWidget(c, 1)

    def refresh(self, topic):
        self.state.setText(self.status_line())
        f = lambda v: "🔒" if v is None else f"{v:g}"
        W.fill_table(self.tbl, [(local_time(s["published_at"]), ltr(s["symbol"]), tr(s["side"].upper()),
                                 tr(STYLE_LABEL.get(s["style"])), W.ScoreChip(s["score"]), W.StatusChip(status_of(s["status"])),
                                 f(s["entry"]), f(s["sl"]), f(s["tp"]), ltr(s.get("note") or ""))
                                for s in self.data.signals])


class ClientStrategiesScreen(_ClientScreen):
    def build_ui(self):
        c = W.Card(tr("Strategies"), "layers", W.label(tr("read only"), "Muted"))
        self.tbl = W.table(["Strategy", "Style", "Market", "Timeframe", "Model", "Access", "Description"], [])
        c.add(self.tbl)
        self.root.addWidget(c, 1)

    def refresh(self, topic):
        fa = self.e.setting("ui.lang") == "fa"
        W.fill_table(self.tbl, [(ltr(s["name"]), W.wrap(W.hbox(W.icon_label(STYLE_ICON.get(s["style"])),
                                                              W.label(tr(STYLE_LABEL.get(s["style"]))), spacing=4)),
                                 tr(MARKET_LABEL.get(s["market"], "")), ltr(s["timeframe"] or "-"), ltr(s["model"] or "-"),
                                 (tr("allowed"), T.SUCCESS) if s["allowed"] else (tr("not in your plan"), W.pal().muted),
                                 (s["desc_fa"] if fa and s["desc_fa"] else s["desc_en"]) or "")
                                for s in self.data.me.get("strategies", [])])


class ClientModelsScreen(ClientStrategiesScreen):
    def build_ui(self):
        c = W.Card(tr("Models"), "box", W.label(tr("active model per strategy"), "Muted"))
        self.tbl = W.table(["Strategy", "Model", "Score output"], [])
        c.add(self.tbl, W.muted(tr("Scores are calibrated probabilities: a score of 70 is about a 70% historical win rate.")))
        self.root.addWidget(c, 1)

    def refresh(self, topic):
        W.fill_table(self.tbl, [(ltr(s["name"]), ltr(s["model"] or tr("baseline (no model yet)")), tr("1-100, calibrated"))
                                for s in self.data.me.get("strategies", [])])


class ClientAccountScreen(_ClientScreen):
    def build_ui(self):
        g = W.Grid([1, 1])
        self.root.addWidget(g, 1)
        self.acc = W.Card(tr("My account"), "user")
        self.acc_body = W.vbox()
        self.acc.add(self.acc_body, W.button(tr("Change password"), "key-round", on_click=self._pw),
                     W.button(tr("Sign out"), "log-out", on_click=self.win.sign_out), "stretch")
        self.sub = W.Card(tr("Subscription"), "credit-card")
        self.sub_body = W.vbox()
        self.sub.add(self.sub_body, W.muted(tr("Renew or change your plan with the payment bot (/pay, /renew) or ask your "
                                               "admin.")), "stretch")
        g.add(0, self.acc)
        g.add(1, self.sub)

    def refresh(self, topic):
        me = self.data.me
        a = me.get("account", {})
        W.clear(self.acc_body)
        self.acc_body.addWidget(W.kv_grid([("Username", "@" + a.get("username", "-")), ("Role", tr(a.get("role", "-"))),
                                           ("Server", self.e.setting("client.server_url") or tr("this PC")),
                                           ("Status", self.status_line())]))
        r = me.get("restrictions", {})
        if r:
            self.acc_body.addWidget(W.label(tr("Restrictions"), "Title"))
            self.acc_body.addWidget(W.muted(", ".join(f"{k}={v}" for k, v in r.items())))
        W.clear(self.sub_body)
        p = me.get("plan")
        self.sub_body.addWidget(W.kv_grid([("Plan", p["plan"] if p else tr("none")),
                                           ("Ends", local_time(p["ends_at"], True) if p else "-")]))

    def _pw(self):
        from ..auth import ChangePasswordDialog
        if ChangePasswordDialog(self.e, forced=False).exec():
            self.toast(tr("Password changed."))


class ClientSettingsScreen(Screen):
    def build(self):
        e = self.e
        ap = W.Card(tr("Appearance and language"), "sun")
        theme = W.Segmented(["system", "light", "dark"], e.setting("ui.theme"), labels=[tr("System"), tr("Light"), tr("Dark")])
        theme.changed.connect(lambda v: self._set("ui.theme", v))
        lang = W.Segmented(["en", "fa"], e.setting("ui.lang"), labels=[tr("English"), tr("Persian")])
        lang.changed.connect(lambda v: self._set("ui.lang", v))
        ap.add(W.kv_grid([("Theme", theme), ("Language", lang)], key_w=100))
        srv = W.Card(tr("Server"), "wifi")
        self.url = QLineEdit(e.setting("client.server_url"))
        self.url.setLayoutDirection(Qt.LeftToRight)
        srv.add(W.field(tr("PSB server address"), self.url),
                W.hbox(W.button(tr("Save"), "download", on_click=self._save_url), "stretch"),
                W.muted(tr("Takes effect at the next sign-in.")))
        self.root.addLayout(W.hbox(ap, srv))
        self.root.addStretch(1)

    def _set(self, k, v):
        self.e.set_setting(k, v, log=False)
        self.win.reapply()

    def _save_url(self):
        self.e.set_setting("client.server_url", self.url.text().strip(), log=False)
        self.toast(tr("Saved."))
