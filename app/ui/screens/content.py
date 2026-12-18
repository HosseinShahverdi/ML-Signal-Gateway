"""App control and news, Legal, Risk, Settings (appearance, connections, security, updates, audit)."""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFrame, QLabel, QLineEdit, QPlainTextEdit, QSpinBox,
                               QTabWidget, QWidget)

from ...core import tokens as T
from ...core.engine import VERSION
from ...core.i18n import ltr, num, tr
from .. import widgets as W
from ..tasks import run_async
from .base import Screen, local_time

SWITCHES = [("switch.crypto_panel", "Crypto exchange panel"), ("switch.member_autotrade", "Auto-trade for members (global)"),
            ("switch.pc_client_signin", "PC client sign-in"), ("switch.arbitrage_visible", "Arbitrage signals visible"),
            ("switch.low_score_popup", "Warning popup for scores below 40"), ("switch.signups", "New sign-ups allowed"),
            ("switch.plans_visible", "Plans and payments visible"), ("maintenance", "Maintenance mode")]


class AppControlScreen(Screen):
    topics = ("news",)

    def build(self):
        e = self.e
        g = W.Grid([2, 2, 2])
        self.root.addWidget(g, 1)
        comp = W.Card(tr("Broadcast news / notification"), "bell")
        self.kind = W.Segmented(["news", "notice", "alert"], "news", labels=[tr("News"), tr("Notice"), tr("Alert")])
        tabs = QTabWidget()
        self.t_en, self.b_en = QLineEdit(), QPlainTextEdit()
        self.t_fa, self.b_fa = QLineEdit(), QPlainTextEdit()
        for t, b, rtl, name in ((self.t_en, self.b_en, False, "English"), (self.t_fa, self.b_fa, True, "Persian")):
            w = QWidget()
            if rtl:
                t.setLayoutDirection(Qt.RightToLeft)
                b.setLayoutDirection(Qt.RightToLeft)
            b.setFixedHeight(90)
            w.setLayout(W.vbox(W.field(tr("Title"), t), W.field(tr("Message"), b), margins=(0, 6, 0, 0)))
            tabs.addTab(w, tr(name))
        self.aud = W.Segmented(["all", "forex", "crypto", "plan", "selected"], "all",
                               labels=[tr("All"), tr("Forex"), tr("Crypto"), tr("Plan"), tr("Selected")])
        self.push, self.pin = W.Toggle(True), W.Toggle(False)
        self.expires = QLineEdit()
        self.expires.setPlaceholderText("YYYY-MM-DD " + tr("(optional)"))
        comp.add(self.kind, tabs, W.field(tr("Audience"), self.aud),
                 W.hbox(W.label(tr("Send push / Telegram")), self.push, 12, W.label(tr("Pin")), self.pin, "stretch"),
                 W.field(tr("Expires"), self.expires), W.button(tr("Publish"), "send", "Primary", self._publish), "stretch")
        g.add(0, comp)
        self.list = W.Card(tr("News and notifications"), "list", W.label(tr("visible in app Profile > bell"), "Muted"))
        self.lbody = W.vbox(spacing=4)
        self.list.add(self.lbody, "stretch")
        g.add(1, W.scroll(self.list))
        right = W.vbox()
        sw = W.Card(tr("Feature switches"), "sliders-horizontal")
        for k, label in SWITCHES:
            sw.add(W.toggle_row(tr(label), e.flag(k) if e.setting(k) else k != "maintenance", lambda v, k=k: e.set_setting(k, v)))
        right.addWidget(sw)
        ver = W.Card(tr("Versions and maintenance"), "info")
        self.minapp, self.minpc = QLineEdit(e.setting("min_app_version", "1.0.0")), QLineEdit(e.setting("min_pc_client_version", VERSION))
        self.mmsg = QLineEdit(e.setting("maintenance.message", "We will be back shortly."))
        ver.add(W.kv_grid([("Minimum mobile app", self.minapp), ("Minimum PC client", self.minpc)], key_w=130),
                W.field(tr("Maintenance message"), self.mmsg),
                W.hbox(W.button(tr("Save"), "download", on_click=self._save_versions), "stretch"),
                W.muted(tr("Older clients are asked to update before they can sign in.")))
        right.addWidget(ver)
        df = W.Card(tr("Defaults for new members"), "user")
        lang = W.Segmented(["en", "fa"], e.setting("default.language", "en"), labels=[tr("English"), tr("Persian")])
        lang.changed.connect(lambda v: e.set_setting("default.language", v))
        theme = W.Segmented(["system", "light", "dark"], e.setting("default.theme", "system"),
                            labels=[tr("System"), tr("Light"), tr("Dark")])
        theme.changed.connect(lambda v: e.set_setting("default.theme", v))
        df.add(W.kv_grid([("Language", lang), ("Theme", theme)], key_w=80))
        right.addWidget(df)
        right.addStretch(1)
        g.add(2, W.scroll(W.wrap(right)))

    def _save_versions(self):
        self.e.set_setting("min_app_version", self.minapp.text().strip())
        self.e.set_setting("min_pc_client_version", self.minpc.text().strip())
        self.e.set_setting("maintenance.message", self.mmsg.text().strip())
        self.toast(tr("Saved."))

    def _publish(self):
        if not (self.t_en.text().strip() or self.t_fa.text().strip()):
            self.toast(tr("Title is required."), error=True)
            return
        if self.guard(self.e.publish_announcement, self.kind.value(), self.t_en.text().strip() or self.t_fa.text().strip(),
                      self.b_en.toPlainText().strip(), self.t_fa.text().strip(), self.b_fa.toPlainText().strip(),
                      self.aud.value(), self.push.isChecked(), self.pin.isChecked(), self.expires.text().strip()):
            for w in (self.t_en, self.t_fa):
                w.clear()
            self.b_en.clear()
            self.b_fa.clear()
            self.toast(tr("Published. Members see it in the bell inbox."))

    def refresh(self, topic):
        W.clear(self.lbody)
        rows = self.e.announcements()
        if not rows:
            self.lbody.addWidget(W.empty(tr("Nothing published yet.")))
        fa = self.e.setting("ui.lang") == "fa"
        for n in rows:
            f = QFrame()
            f.setObjectName("Row")
            title = (n["title_fa"] if fa and n["title_fa"] else n["title_en"])
            f.setLayout(W.hbox(W.icon_label("pin" if n["pinned"] else "bell", W.pal().accent if n["pinned"] else None),
                               W.wrap(W.vbox(W.label(title, bold=True),
                                             W.label(tr("{a} / {d} / {r} read", a=tr(n["audience"].capitalize()),
                                                        d=local_time(n["created_at"], True), r=n["reads"]), "Small"), spacing=0)),
                               "stretch", W.Badge(n["kind"].upper()),
                               W.button("", "pin", "Ghost", lambda _=False, n=n: self.e.set_announcement_pin(n["id"], not n["pinned"]),
                                        tr("Unpin") if n["pinned"] else tr("Pin")),
                               W.button("", "trash-2", "Ghost", lambda _=False, n=n: self._delete(n["id"]), tr("Delete")),
                               margins=(8, 5, 8, 5)))
            self.lbody.addWidget(f)

    def _delete(self, nid):
        if W.confirm(self, tr("Delete"), tr("Delete this item for everyone?")):
            self.e.delete_announcement(nid)


class LegalScreen(Screen):
    topics = ("legal",)

    def build(self):
        self.sel = None
        g = W.Grid([2, 5, 2])
        self.root.addWidget(g, 1)
        docs = W.Card(tr("Documents"), "file-text")
        self.dlist = W.vbox(spacing=4)
        docs.add(self.dlist, W.button(tr("New document"), "plus", on_click=self._new), "stretch")
        g.add(0, docs)
        self.ed = W.Card()
        self.title_en, self.title_fa = QLineEdit(), QLineEdit()
        self.title_fa.setLayoutDirection(Qt.RightToLeft)
        self.body_en, self.body_fa = QPlainTextEdit(), QPlainTextEdit()
        self.body_en.setLayoutDirection(Qt.LeftToRight)
        self.body_fa.setLayoutDirection(Qt.RightToLeft)
        self.ed_title = W.label("", "Title")
        self.ed.add(self.ed_title, W.hbox(W.field(tr("Title (English)"), self.title_en), W.field(tr("Title (Persian)"), self.title_fa)))
        self.ed.body.addLayout(W.hbox(W.field(tr("Body (English)"), self.body_en), W.field(tr("Body (Persian)"), self.body_fa)), 1)
        g.add(1, self.ed)
        pub = W.Card(tr("Publishing"), "send")
        self.reaccept, self.signup = W.Toggle(True), W.Toggle(True)
        self.eff = QLineEdit(dt.date.today().isoformat())
        self.ver_lbl = W.label("", "Value")
        self.acc_lbl = W.label("", "Small", wrap_=True)
        pub.add(W.hbox(W.label(tr("Require re-acceptance after publish")), "stretch", self.reaccept),
                W.hbox(W.label(tr("Show at sign-up (checkbox + link)")), "stretch", self.signup),
                W.field(tr("Effective date"), self.eff), W.field(tr("Version"), self.ver_lbl),
                W.button(tr("Save draft"), "download", on_click=self._save),
                W.button(tr("Publish new version"), "send", "Primary", self._publish),
                W.button(tr("Preview in app"), "smartphone", on_click=self._preview),
                W.label(tr("Acceptance"), "Title"), self.acc_lbl,
                W.muted(tr("Members see the text in their language and accept it before using the app. Every acceptance "
                           "is stored with version, time and device.")), "stretch")
        g.add(2, pub)

    def refresh(self, topic):
        docs = self.e.legal_docs()
        if self.sel not in [d["id"] for d in docs]:
            self.sel = docs[0]["id"] if docs else None
        W.clear(self.dlist)
        for d in docs:
            f = QFrame()
            f.setObjectName("RowSel" if d["id"] == self.sel else "Row")
            f.setLayout(W.hbox(W.wrap(W.vbox(W.label(d["title_en"], bold=True),
                                             W.label(f"v{num(d['version'])} - EN + FA", "Small"), spacing=0)),
                               "stretch", W.Badge(d["status"].upper()), margins=(8, 5, 8, 5)))
            f.mousePressEvent = lambda _e, i=d["id"]: self._pick(i)
            f.setCursor(Qt.PointingHandCursor)
            self.dlist.addWidget(f)
        d = self.e.legal_doc(self.sel) if self.sel else None
        if not d:
            return
        nxt = d["version"] + 1 if d["status"] == "published" else d["version"]
        self.ed_title.setText(tr("{n} - v{v}  editing draft v{n2}", n=d["title_en"], v=d["version"], n2=nxt))
        self.ver_lbl.setText(tr("v{v} (draft)", v=nxt) if d["status"] != "published" or nxt != d["version"] else f"v{d['version']}")
        self.title_en.setText(d["title_en"])
        self.title_fa.setText(d["title_fa"])
        self.body_en.setPlainText(d["body_en"])
        self.body_fa.setPlainText(d["body_fa"])
        self.reaccept.setChecked(bool(d["require_reaccept"]))
        self.signup.setChecked(bool(d["show_at_signup"]))
        total = self.e.member_count()
        self.acc_lbl.setText("\n".join(f"{x['title_en']} v{x['version']}: {x['accepted']} / {total}"
                                       for x in docs if x["status"] == "published"))

    def _pick(self, i):
        self.sel = i
        self.refresh("legal")

    def _save(self, quiet=False):
        self.sel = self.e.save_legal_draft(self.sel, self.title_en.text(), self.title_fa.text(), self.body_en.toPlainText(),
                                           self.body_fa.toPlainText(), self.reaccept.isChecked(), self.signup.isChecked(),
                                           self.eff.text().strip())
        if not quiet:
            self.toast(tr("Draft saved."))

    def _publish(self):
        if not W.confirm(self, tr("Publish new version"), tr("Publish this version? Members will see it on their next open.")):
            return
        self._save(quiet=True)
        self.e.publish_legal(self.sel)
        self.toast(tr("Published. Members must re-accept on next open.") if self.reaccept.isChecked() else tr("Published."))

    def _new(self):
        d = W.Dialog(self, tr("New document"))
        key = d.combo(tr("Type"), [(tr("Terms of Service"), "tos"), (tr("Privacy Policy"), "privacy"),
                                   (tr("Risk Disclaimer"), "risk"), (tr("Payment Terms"), "payment")])
        if d.run(tr("Create")):
            self.sel = self.e.new_legal_doc(key.currentData(), key.currentText())

    def _preview(self):
        fa = self.e.setting("ui.lang") == "fa"
        d = W.Dialog(self, tr("Preview in app"), 380)
        body = QPlainTextEdit(self.body_fa.toPlainText() if fa else self.body_en.toPlainText())
        body.setReadOnly(True)
        body.setLayoutDirection(Qt.RightToLeft if fa else Qt.LeftToRight)
        body.setMinimumHeight(360)
        d.add(W.label(self.title_fa.text() if fa else self.title_en.text(), "H2"), body,
              W.checkbox(tr("I have read and accept")), W.button(tr("Continue"), kind="Primary"))
        d.run(tr("Close"))


class RiskScreen(Screen):
    topics = ("mode", "settings")

    def build(self):
        g = W.Grid([1, 1])
        self.root.addWidget(g, 1)
        e = self.e
        c = W.Card(tr("Execution limits"), "shield", W.label(tr("never block publishing"), "Muted"))
        pairs = []
        for key, label, kind, default in (("limit.min_score", "Min score to auto-execute (global floor)", int, 55),
                                          ("limit.max_open_trades", "Max open trades", int, 5),
                                          ("limit.max_daily_loss_pct", "Max daily loss", float, 3.0),
                                          ("limit.drawdown_halt_pct", "Drawdown halt", float, 8.0),
                                          ("limit.max_risk_per_trade_pct", "Max risk per trade", float, 1.0),
                                          ("limit.spread_flag_pts", "Spread flag above (pts)", int, 35),
                                          ("mt5.volume", "MT5 lot per signal", float, 0.10),
                                          ("exchange.order_usdt", "Exchange order size (USDT x risk %)", float, 20)):
            v = e.setting(key, str(default)) or str(default)
            if kind is float:
                w = QDoubleSpinBox(decimals=2, maximum=100000, value=float(v))
                if "pct" in key:
                    w.setSuffix(" %")
            else:
                w = QSpinBox(maximum=100000, value=int(float(v)))
            w.valueChanged.connect(lambda val, k=key: e.set_setting(k, val))
            pairs.append((label, w))
        c.add(W.kv_grid(pairs, key_w=220), "stretch")
        g.add(0, c)
        self.ctl = W.Card(tr("Safety controls"), "shield")
        self.ctl_body = W.vbox()
        self.ctl.add(self.ctl_body, "stretch")
        g.add(1, self.ctl)

    def refresh(self, topic):
        W.clear(self.ctl_body)
        e = self.e
        self.ctl_body.addWidget(W.kv_grid([("Mode", tr(e.mode)), ("Kill switch", tr("ON") if e.flag("kill_switch") else tr("off")),
                                           ("Member exchange auto-trade", tr("paused") if e.flag("member_autotrade_paused") else tr("running"))]))
        self.ctl_body.addWidget(W.toggle_row(tr("Pause all member exchange auto-trade"), e.flag("member_autotrade_paused"),
                                             lambda v: e.set_setting("member_autotrade_paused", v), "pause"))
        self.ctl_body.addWidget(W.muted(tr("Triggers for HALTED: kill switch, daily loss / drawdown limit, MT5 disconnected, "
                                           "model load error. Resume always returns to PAPER.")))
        self.ctl_body.addWidget(W.label(tr("Risk flags"), "Title"))
        self.ctl_body.addWidget(W.muted(tr("Spread above the limit and alerts marked as news each lower the score by 5 "
                                           "(total penalty capped at -15). The breakdown is shown on every signal.")))


class SettingsScreen(Screen):
    topics = ("audit", "settings")

    def build(self):
        e = self.e
        g = W.Grid([1, 1, 1])
        self.root.addWidget(g, 1)
        # ---- column 1: appearance + security
        ap = W.Card(tr("Appearance and language"), "sun")
        theme = W.Segmented(["system", "light", "dark"], e.setting("ui.theme"), labels=[tr("System"), tr("Light"), tr("Dark")])
        theme.changed.connect(lambda v: self._ui("ui.theme", v))
        lang = W.Segmented(["en", "fa"], e.setting("ui.lang"), labels=[tr("English"), tr("Persian")])
        lang.changed.connect(lambda v: self._ui("ui.lang", v))
        direction = W.Segmented(["Auto", "LTR", "RTL"], e.setting("ui.direction"), labels=[tr("Auto"), tr("LTR"), tr("RTL")])
        direction.changed.connect(lambda v: self._ui("ui.direction", v))
        density = W.Segmented(["Compact", "Normal"], e.setting("ui.density"), labels=[tr("Compact"), tr("Normal")])
        density.changed.connect(lambda v: self._ui("ui.density", v))
        digits = W.Segmented(["0", "1"], e.setting("ui.persian_digits"), labels=["0-9", "۱۲۳"])
        digits.changed.connect(lambda v: self._ui("ui.persian_digits", v))
        cal = W.Segmented(["0", "1"], e.setting("ui.jalali"), labels=[tr("Gregorian"), tr("Jalali")])
        cal.changed.connect(lambda v: self._ui("ui.jalali", v))
        ap.add(W.kv_grid([("Theme", theme), ("Language", lang), ("Layout direction", direction), ("Density", density),
                          ("Digits", digits), ("Calendar", cal)], key_w=110))
        sec = W.Card(tr("Encryption and security"), "shield")
        self.sec_body = W.vbox(spacing=4)
        sec.add(self.sec_body, W.muted(tr("Exchange secrets are write-only: stored encrypted, never shown or logged. "
                                          "Passwords use Argon2. Admin never sees a member password.")),
                W.hbox(W.online_disabled(W.button(tr("Rotate keys now"), "refresh-cw", on_click=self._rotate), self.e),
                       W.online_disabled(W.button(tr("Backup now"), "download", on_click=self._backup), self.e),
                       W.button(tr("Open data folder"), "database", on_click=self._open_dir), "stretch"),
                W.button(tr("Change my password"), "key-round", on_click=self._change_pw))
        g.add(0, ap, sec, "stretch")
        # ---- column 2: connections
        con = W.Card(tr("Webhook server"), "link")
        self.port = QSpinBox(minimum=1024, maximum=65535, value=int(e.setting("server.port", "8765")))
        self.public = QLineEdit(e.setting("server.public_url"))
        self.public.setPlaceholderText("https://hook.example.com")
        self.public.setLayoutDirection(Qt.LeftToRight)
        self.secret_lbl = W.label("", "Mono")
        self.srv_state = W.label("", "Small", wrap_=True)
        self.feed = QComboBox()
        for k, t in (("auto", "Auto (Binance + MT5)"), ("binance", "Binance only"), ("mt5", "MT5 only"),
                     ("demo", "Demo feed (testing)")):
            self.feed.addItem(tr(t), k)
        self.feed.setCurrentIndex(max(0, self.feed.findData(e.setting("feed.source", "auto"))))
        self.feed.currentIndexChanged.connect(lambda _i: e.set_setting("feed.source", self.feed.currentData()))
        con.add(W.kv_grid([("Port", self.port), ("Public URL", self.public), ("Secret", self.secret_lbl)], key_w=80),
                W.hbox(W.button(tr("Save and restart"), "refresh-cw", on_click=self._save_server),
                       W.button(tr("Test"), "play", on_click=self._test_server), "stretch"),
                W.hbox(W.button(tr("Copy secret"), "copy", on_click=lambda: self._copy(e.secret("webhook.secret"))),
                       W.button(tr("New secret"), "key-round", on_click=self._new_secret), "stretch"),
                self.srv_state, W.field(tr("Price feed"), self.feed))
        self.mt5_path, self.mt5_login, self.mt5_server = (QLineEdit(e.setting("mt5.path")), QLineEdit(e.setting("mt5.login")),
                                                          QLineEdit(e.setting("mt5.server")))
        self.mt5_pw = QLineEdit()
        self.mt5_pw.setEchoMode(QLineEdit.Password)
        self.mt5_pw.setPlaceholderText(tr("unchanged") if e.secret("mt5.password") else "")
        self.mt5_path.setPlaceholderText(tr("terminal64.exe path (optional)"))
        for w in (self.mt5_path, self.mt5_login, self.mt5_server, self.mt5_pw):
            w.setLayoutDirection(Qt.LeftToRight)
        self.mt5_state = W.label("", "Small", wrap_=True)
        mt5 = W.Card(tr("MT5 terminal (admin)"), "monitor")
        mt5.add(W.kv_grid([("Terminal path", self.mt5_path), ("Login", self.mt5_login), ("Server", self.mt5_server),
                           ("Password", self.mt5_pw)], key_w=90),
                W.hbox(W.button(tr("Save and connect"), "monitor", on_click=self._mt5), "stretch"), self.mt5_state)
        tg = W.Card(tr("Telegram and push"), "send")
        tg.add(W.hbox(W.label(tr("Telegram bot and channel are set in Publish.")), "stretch",
                      W.button(tr("Open Publish"), "send", on_click=lambda: self.win.go("publish"))),
               W.muted(tr("Push notifications (FCM) are configured with the Android app (phase 2).")))
        g.add(1, con, mt5, tg, "stretch")
        # ---- column 3: updates + audit
        up = W.Card(tr("Updates"), "download")
        self.up_state = W.label("", "Small", wrap_=True)
        self.repo = QLineEdit(e.setting("update.repo"))
        self.repo.setLayoutDirection(Qt.LeftToRight)
        self.uurl = QLineEdit(e.setting("update.url"))
        self.uurl.setLayoutDirection(Qt.LeftToRight)
        self.uurl.setPlaceholderText(tr("optional: https://your-host/psb/update.json (overrides GitHub)"))
        self.utoken = QLineEdit()
        self.utoken.setEchoMode(QLineEdit.Password)
        self.utoken.setPlaceholderText(tr("unchanged") if e.secret("update.token") else tr("GitHub token (read access)"))
        self.utoken.setLayoutDirection(Qt.LeftToRight)
        self.install_btn = W.button(tr("Download and install"), "download", "Primary", self._install)
        self.install_btn.setEnabled(False)
        up.add(W.kv_grid([("Current version", f"v{VERSION}"), ("Repository", self.repo),
                          ("Manifest URL", self.uurl), ("Token", self.utoken)], key_w=110),
               W.toggle_row(tr("Check for updates at start"), e.flag("update.auto_check"),
                            lambda v: e.set_setting("update.auto_check", v)),
               W.hbox(W.button(tr("Save"), "download", on_click=self._save_update),
                      W.button(tr("Check now"), "refresh-cw", on_click=self._check_update), self.install_btn, "stretch"),
               self.up_state,
               W.muted(tr("Updates come from GitHub Releases, are verified with SHA-256 and installed after the program "
                          "closes; it then restarts. Your data folder is never touched.")))
        sv = W.Card(tr("Server connection"), "globe")
        from ...core import connection as _conn
        self.srv = QLineEdit(_conn.api_url())
        self.srv.setLayoutDirection(Qt.LeftToRight)
        self.srv.setPlaceholderText("https://your-host/psb/api.php")
        kind, path = _conn.source()
        self.srv_src = W.label(tr("Source: {k} ({p})", k=kind, p=path), "Small", wrap_=True)
        self.wh_url = self._webhook_url()
        self.wh_lbl = W.label(tr("Webhook URL: {u}", u=self.wh_url), "Small", wrap_=True)
        self.wh_lbl.setLayoutDirection(Qt.LeftToRight)
        self.cron_lbl = W.label("", "Small", wrap_=True)
        sv.add(W.kv_grid([("API URL", self.srv)], key_w=110),
               self.srv_src,
               self.wh_lbl,
               W.hbox(W.button(tr("Copy webhook URL"), "copy", "Ghost", self._copy_webhook), "stretch"),
               self.cron_lbl,
               W.hbox(W.button(tr("Save server"), "check", "Primary", self._save_api_server),
                      W.button(tr("Reset to default"), "refresh-cw", "Ghost", self._reset_server), "stretch"),
               W.muted(tr("The client always talks to this central server. Saved on this PC; no local database.")))
        self.audit = W.Card(tr("Audit log"), "terminal", W.label(tr("append-only"), "Muted"))
        self.audit_txt = QPlainTextEdit()
        self.audit_txt.setObjectName("Mono")
        self.audit_txt.setReadOnly(True)
        self.audit_txt.setLayoutDirection(Qt.LeftToRight)
        self.audit_txt.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.audit.add(self.audit_txt)
        g.add(2, up, sv, self.audit)

    def refresh(self, topic):
        e = self.e
        sec = e.secret("webhook.secret")
        self.secret_lbl.setText(sec[:4] + "••••••••" + sec[-2:] if sec else "-")
        svc = self.win.svc
        st = svc.state if svc else {}
        self.srv_state.setText(tr("Server: {s}", s=st.get("server", "-")) + "\n" +
                               tr("TradingView URL: {u}", u=(e.setting("server.public_url").rstrip("/") or
                                                            f"http://<public-address>:{e.setting('server.port')}") + "/webhook"))
        self.mt5_state.setText(tr("MT5: {s}", s=st.get("mt5", "-")))
        self.up_state.setText(tr("Last check: {s}", s=e.setting("update.last_check", "-")))
        self._refresh_cron()
        W.clear(self.sec_body)
        for t, s, ok in (("Field encryption (AES-256-GCM)", tr("active"), True),
                         ("Master key protection", e.key_protection, e.key_protection == "dpapi"),
                         ("Passwords (Argon2id)", tr("active"), True),
                         ("Last key rotation", local_time(e.last_rotation(), True), True),
                         ("Last encrypted backup", e.last_backup(), e.last_backup() != "-")):
            self.sec_body.addWidget(W.wrap(W.hbox(W.icon_label("circle-check" if ok else "circle-x", T.SUCCESS if ok else T.WARNING),
                                                  W.label(tr(t)), "stretch", W.label(s, "Small"), spacing=6)))
        self.audit_txt.setPlainText("\n".join(f"{local_time(r['created_at'], True)}  {r['actor']:<10} {r['action']}"
                                              f"{' ' + r['target'] if r['target'] else ''}{' (' + r['detail'] + ')' if r['detail'] else ''}"
                                              for r in e.audit_rows(150)))

    # -- actions ------------------------------------------------------------------------
    def _ui(self, key, value):
        self.e.set_setting(key, value, log=False)
        self.win.reapply()

    def _copy(self, text):
        QGuiApplication.clipboard().setText(text)
        self.toast(tr("Copied."))

    def _save_server(self):
        self.e.set_setting("server.port", self.port.value())
        self.e.set_setting("server.public_url", self.public.text().strip())
        if self.win.svc:
            self.win.svc.restart_server()
        self.refresh("settings")
        self.toast(tr("Saved."))

    def _test_server(self):
        from ...services.net import get
        port = self.e.setting("server.port")
        urls = [f"http://127.0.0.1:{port}/health"]
        if self.e.setting("server.public_url"):
            urls.append(self.e.setting("server.public_url").rstrip("/") + "/health")

        def job():
            out = []
            for u in urls:
                try:
                    get(u, timeout=6)
                    out.append(f"OK  {u}")
                except Exception as ex:  # noqa: BLE001
                    out.append(f"FAIL {u}: {ex}")
            return "\n".join(out)
        run_async(job, lambda r, err: W.info(self, tr("Test"), r or str(err), error="FAIL" in (r or "FAIL")))

    def _new_secret(self):
        if W.confirm(self, tr("New secret"), tr("Create a new webhook secret? Every TradingView alert must be updated with it.")):
            import secrets
            self.e.set_secret("webhook.secret", secrets.token_hex(16))
            self.refresh("settings")

    def _mt5(self):
        e = self.e
        e.set_setting("mt5.path", self.mt5_path.text().strip())
        e.set_setting("mt5.login", self.mt5_login.text().strip())
        e.set_setting("mt5.server", self.mt5_server.text().strip())
        if self.mt5_pw.text():
            e.set_secret("mt5.password", self.mt5_pw.text())
            self.mt5_pw.clear()
        mt5 = e.services.get("mt5")
        if mt5:
            ok, msg = mt5.connect()
            if self.win.svc:
                self.win.svc._set("mt5", msg)
            self.mt5_state.setText(msg)
            self.mt5_state.setStyleSheet(f"color:{T.SUCCESS if ok else T.DANGER};")

    def _rotate(self):
        if W.confirm(self, tr("Rotate keys now"), tr("Re-encrypt every secret with a new key?")):
            n = self.guard(self.e.rotate_keys)
            if n is not None:
                self.toast(tr("{n} values re-encrypted.", n=n))
                self.refresh("settings")

    def _backup(self):
        p = self.guard(self.e.backup)
        if p:
            self.toast(tr("Encrypted backup saved: {p}", p=p.name))
            self.refresh("settings")

    def _open_dir(self):
        path = str(self.e.dir)
        if sys.platform == "win32":
            os.startfile(path)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", path])

    def _change_pw(self):
        from ..auth import ChangePasswordDialog
        if ChangePasswordDialog(self.e, forced=False).exec():
            self.toast(tr("Password changed."))

    def _webhook_url(self) -> str:
        return self.e.webhook_url() if hasattr(self.e, "webhook_url") else "-"

    def _copy_webhook(self):
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(self._webhook_url())
        self.toast(tr("Webhook URL copied."))

    def _refresh_cron(self):
        from ...core.remote_engine import RemoteEngine
        if not isinstance(self.e, RemoteEngine):
            self.cron_lbl.setText("")
            return

        def done(r, err):
            if err or not isinstance(r, dict) or not r.get("last_run"):
                self.cron_lbl.setText(tr("Server tracker: no cron run recorded yet."))
                self.cron_lbl.setStyleSheet(f"color:{T.DANGER};")
                return
            age = int(r.get("age_s") or 0)
            stale = age > 300
            self.cron_lbl.setText(tr("Server tracker: last run {t} ({m} min ago), {n} open, {k} transitions",
                                     t=r["last_run"], m=age // 60, n=r.get("open_signals", 0),
                                     k=r.get("transitions", 0)))
            self.cron_lbl.setStyleSheet(f"color:{T.DANGER if stale else T.SUCCESS};")
        run_async(self.e.cron_status, done)

    def _save_api_server(self):
        from ...core import connection as _conn
        _conn.save_api_url(self.srv.text())
        kind, path = _conn.source()
        self.srv_src.setText(tr("Source: {k} ({p})", k=kind, p=path))
        self.toast(tr("Server saved. Restart PSB to reconnect."))

    def _reset_server(self):
        from ...core import connection as _conn
        url = _conn.reset_to_default()
        self.srv.setText(url)
        kind, path = _conn.source()
        self.srv_src.setText(tr("Source: {k} ({p})", k=kind, p=path))
        self.toast(tr("Reset to the bundled server URL. Restart PSB to apply."))

    def _save_update(self):
        self.e.set_setting("update.repo", self.repo.text().strip())
        self.e.set_setting("update.url", self.uurl.text().strip())
        if self.utoken.text().strip():
            self.e.set_secret("update.token", self.utoken.text().strip())
            self.utoken.clear()
            self.utoken.setPlaceholderText(tr("unchanged"))
        self.toast(tr("Saved."))

    def _check_update(self):
        up = self.e.services.get("updater")
        if not up:
            return
        self.up_state.setText(tr("Checking..."))

        def done(r, err):
            if err:
                self.up_state.setText(str(err))
                return
            if r["available"]:
                self.up_state.setText(tr("Version {v} is available.", v=r["version"]) + "\n" + (r["notes"] or "")[:300])
                self.install_btn.setEnabled(True)
            else:
                self.up_state.setText(tr("You have the latest version."))
        run_async(up.check, done)

    def _install(self):
        up = self.e.services.get("updater")
        if not W.confirm(self, tr("Download and install"), tr("Download the update, close PSB and restart it?")):
            return
        self.up_state.setText(tr("Downloading..."))

        def done(path, err):
            if err:
                self.up_state.setText(str(err))
                return
            try:
                up.install(path)
            except Exception as ex:  # noqa: BLE001
                self.up_state.setText(str(ex))
                return
            from PySide6.QtWidgets import QApplication
            QApplication.instance().quit()
        run_async(up.download, done)
