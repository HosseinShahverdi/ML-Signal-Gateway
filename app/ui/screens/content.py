"""Screens 12, 14, 15: App control and news, Legal, Settings; Risk."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QFrame, QLineEdit, QPlainTextEdit, QSpinBox

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from ...core.store import News
from .. import widgets as W
from .base import Screen


class AppControlScreen(Screen):
    topics = ("news",)

    def build(self):
        g = W.Grid([2, 2, 2])
        self.root.addWidget(g, 1)
        comp = W.Card(tr("Broadcast news / notification"), "bell")
        self.lang = W.ChipBar(["English", "Persian"], "English")
        self.kind = W.Segmented(["News", "Notice", "Alert"], "News")
        self.title = QLineEdit(tr("Market update"))
        self.body = QPlainTextEdit(tr("Gold volatility is high around the Fed speech.\n"
                                      "Expect lower scores and wider spreads until 19:00 UTC."))
        self.body.setFixedHeight(80)
        self.aud = W.Segmented(["All", "Forex", "Crypto", "Plan", "Selected"], "All")
        self.push, self.pin = W.Toggle(True), W.Toggle(False)
        self.expires = QLineEdit("2026-11-18")
        comp.add(W.hbox(self.lang, "stretch", self.kind), W.field(tr("Title"), self.title),
                 W.field(tr("Message"), self.body), W.field(tr("Audience"), self.aud),
                 W.hbox(W.label(tr("Send push")), self.push, 12, W.label(tr("Pin")), self.pin, "stretch"),
                 W.field(tr("Expires"), self.expires),
                 W.button(tr("Publish"), "send", "Primary", self._publish), "stretch")
        g.add(0, comp)
        self.list = W.Card(tr("News and notifications"), "list", W.label(tr("visible in app Profile > bell"), "Muted"))
        self.lbody = W.vbox(spacing=4)
        self.list.add(self.lbody, "stretch")
        g.add(1, W.scroll(self.list))

        right = W.vbox()
        sw = W.Card(tr("Feature switches"), "sliders-horizontal")
        for k, v in self.store.switches.items():
            sw.add(W.toggle_row(tr(k), v, lambda on, k=k: self._switch(k, on)))
        right.addWidget(sw)
        ver = W.Card(tr("Versions and legal"), "info")
        ver.add(W.kv_grid([("Minimum mobile app", QLineEdit("1.2.0")), ("Minimum PC client", QLineEdit("1.0.0")),
                           ("Terms version", tr("v3 (re-accept)"))]),
                W.field(tr("Maintenance message (EN / FA)"), QLineEdit(tr("We will be back shortly."))),
                W.muted(tr("Changes reach open apps within seconds.")))
        right.addWidget(ver)
        df = W.Card(tr("Defaults for new members"), "user")
        df.add(W.kv_grid([("Language", W.Segmented(["English", "Persian"])),
                          ("Theme", W.Segmented(["System", "Light", "Dark"])),
                          ("Digits", W.Segmented(["0-9", "۱۲۳"], labels=["0-9", "۱۲۳"])),
                          ("Calendar", W.Segmented(["Gregorian", "Jalali"]))], key_w=70))
        right.addWidget(df)
        right.addStretch(1)
        g.add(2, W.scroll(W.wrap(right)))
        self.refresh("init")

    def _switch(self, k, on):
        self.store.switches[k] = on
        self.store.log("admin", f"switch '{k}' {'on' if on else 'off'}")

    def _publish(self):
        if not self.title.text().strip():
            return
        n = News(self.title.text().strip(), self.body.toPlainText().strip(), self.aud.value(), "Today", 0,
                 self.kind.value().upper(), self.pin.isChecked())
        self.store.publish_news(n)
        self.win.toast(tr("Published. Members see it in the bell inbox."))

    def refresh(self, topic):
        while self.lbody.count():
            it = self.lbody.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for n in sorted(self.store.news, key=lambda x: not x.pinned):
            f = QFrame()
            f.setObjectName("Row")
            f.setLayout(W.hbox(W.icon_label("pin" if n.pinned else "bell", W.pal().accent if n.pinned else None),
                               W.wrap(W.vbox(W.label(tr(n.title), bold=True),
                                             W.label(tr("{a} / {d} / {r} read", a=tr(n.audience), d=tr(n.date), r=n.reads),
                                                     "Small"), spacing=0)), "stretch", W.Badge(n.kind),
                               margins=(8, 5, 8, 5)))
            self.lbody.addWidget(f)


class LegalScreen(Screen):
    topics = ("legal",)

    def build(self):
        self.sel = "tos"
        g = W.Grid([2, 5, 2])
        self.root.addWidget(g, 1)
        self.docs = W.Card(tr("Documents"), "file-text")
        self.dlist = W.vbox(spacing=4)
        self.docs.add(self.dlist)
        self.docs.add(W.button(tr("New document"), "plus"))
        self.acc = W.Card(tr("Acceptance"), "check")
        self.docs.add(self.acc, "stretch")
        g.add(0, self.docs)
        self.ed = W.Card()
        self.title_en, self.title_fa = QLineEdit(), QLineEdit()
        self.title_fa.setLayoutDirection(Qt.RightToLeft)
        self.body_en, self.body_fa = QPlainTextEdit(), QPlainTextEdit()
        self.body_en.setLayoutDirection(Qt.LeftToRight)
        self.body_fa.setLayoutDirection(Qt.RightToLeft)
        self.ed_title = W.label("", "Title")
        self.ed.add(W.hbox(self.ed_title, "stretch", W.ChipBar(["English", "Persian"], multi=True,
                                                               checked=["English", "Persian"])),
                    W.hbox(W.field(tr("Title (English)"), self.title_en), W.field(tr("Title (Persian)"), self.title_fa)))
        bodies = W.hbox(W.field(tr("Body (English)"), self.body_en), W.field(tr("Body (Persian)"), self.body_fa))
        self.ed.body.addLayout(bodies, 1)
        g.add(1, self.ed)
        pub = W.Card(tr("Publishing"), "send")
        self.reaccept = W.Toggle(True)
        self.ver_lbl = W.label("", "Value")
        pub.add(W.wrap(W.hbox(W.label(tr("Require re-acceptance after publish")), "stretch", self.reaccept)),
                W.wrap(W.hbox(W.label(tr("Show at sign-up (checkbox + link)")), "stretch", W.Toggle(True))),
                W.field(tr("Effective date"), QLineEdit("2026-11-20")), W.field(tr("Version"), self.ver_lbl),
                W.button(tr("Save draft"), "download", on_click=self._save),
                W.button(tr("Publish new version"), "send", "Primary", self._publish),
                W.button(tr("Preview in app"), "smartphone"),
                W.muted(tr("Members see the text in their language and accept it before using the app. Every acceptance "
                           "is stored with version, time and device.")), "stretch")
        g.add(2, pub)
        self.refresh("init")

    def _doc(self):
        return next(d for d in self.store.legal if d.key == self.sel)

    def refresh(self, topic):
        while self.dlist.count():
            it = self.dlist.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for d in self.store.legal:
            f = QFrame()
            f.setObjectName("RowSel" if d.key == self.sel else "Row")
            f.setLayout(W.hbox(W.wrap(W.vbox(W.label(tr(d.name), bold=True),
                                             W.label(tr("v{v} - EN + FA", v=d.version), "Small"), spacing=0)),
                               "stretch", W.Badge(d.status), margins=(8, 5, 8, 5)))
            f.mousePressEvent = lambda _e, k=d.key: self._pick(k)
            f.setCursor(Qt.PointingHandCursor)
            self.dlist.addWidget(f)
        lay = self.acc.body
        while lay.count() > 1:
            it = lay.takeAt(1)
            if it.widget():
                it.widget().deleteLater()
        self.acc.add(W.kv_grid([(f"{tr(d.name)} v{num(d.version)}", d.accepted or "-") for d in self.store.legal
                                if d.status == "PUBLISHED"], key_w=110))
        d = self._doc()
        nxt = d.version + 1 if d.status == "PUBLISHED" else d.version
        self.ed_title.setText(tr("{n} - v{v}  editing draft v{n2}", n=tr(d.name), v=d.version, n2=nxt))
        self.ver_lbl.setText(tr("v{v} (draft)", v=nxt))
        self.title_en.setText(d.name)
        self.title_fa.setText(d.title_fa)
        self.body_en.setPlainText(d.body_en)
        self.body_fa.setPlainText(d.body_fa)

    def _pick(self, k):
        self.sel = k
        self.refresh("legal")

    def _save(self):
        d = self._doc()
        d.body_en, d.body_fa, d.title_fa = self.body_en.toPlainText(), self.body_fa.toPlainText(), self.title_fa.text()
        self.store.log("admin", f"save draft {d.name}")
        self.win.toast(tr("Draft saved."))

    def _publish(self):
        self._save()
        self.store.publish_legal(self.sel, self.reaccept.isChecked())
        self.win.toast(tr("Published. Members must re-accept on next open.") if self.reaccept.isChecked()
                       else tr("Published."))


class RiskScreen(Screen):
    def build(self):
        g = W.Grid([1, 1])
        self.root.addWidget(g, 1)
        g.add(0, _limits_card(self.store))
        ctl = W.Card(tr("Safety controls"), "shield")
        ctl.add(W.kv_grid([("Mode", tr(self.store.mode)), ("Kill switch", tr("ON") if self.store.kill_switch else tr("off")),
                           ("Member exchange auto-trade", tr("paused") if self.store.member_autotrade_paused else tr("running"))]),
                W.toggle_row(tr("Pause all member exchange auto-trade"), self.store.member_autotrade_paused,
                             self._pause_members, "pause"),
                W.muted(tr("Triggers for HALTED: kill switch, daily loss / drawdown limit, MT5 disconnected, model load error. "
                           "Resume always returns to PAPER.")),
                W.label(tr("Risk flags"), "Title"),
                W.muted(tr("Spread, session, news, volatility, drawdown: shown on every signal and optionally penalize the "
                           "score (capped at -15, breakdown shown).")), "stretch")
        g.add(1, ctl)

    def _pause_members(self, on):
        self.store.member_autotrade_paused = on
        self.store.log("admin", f"member exchange auto-trade {'paused' if on else 'resumed'}")


def _limits_card(store) -> W.Card:
    c = W.Card(tr("Execution limits"), "shield", W.label(tr("never block publishing"), "Muted"))
    pairs = []
    for k, v in store.limits.items():
        if isinstance(v, float):
            w = QDoubleSpinBox(decimals=1, maximum=100, value=v, suffix=" %")
        else:
            w = QSpinBox(maximum=1000, value=v)
        w.valueChanged.connect(lambda val, k=k: (store.limits.__setitem__(k, val), store.log("admin", f"limit {k}={val}")))
        pairs.append((k, w))
    c.add(W.kv_grid(pairs, key_w=160))
    return c


class SettingsScreen(Screen):
    topics = ("audit",)

    def build(self):
        g = W.Grid([1, 1, 1])
        self.root.addWidget(g, 1)
        st = self.store.settings
        ap = W.Card(tr("Appearance and language"), "sun")
        theme = W.Segmented(["system", "light", "dark"], st["theme"], labels=[tr("System"), tr("Light"), tr("Dark")])
        theme.changed.connect(lambda v: self._set("theme", v))
        lang = W.Segmented(["en", "fa"], st["lang"], labels=[tr("English"), tr("Persian")])
        lang.changed.connect(lambda v: self._set("lang", v))
        direction = W.Segmented(["Auto", "LTR", "RTL"], st["direction"])
        direction.changed.connect(lambda v: self._set("direction", v))
        digits = W.Segmented(["latin", "persian"], "persian" if st["persian_digits"] else "latin", labels=["0-9", "۱۲۳"])
        digits.changed.connect(lambda v: self._set("persian_digits", v == "persian"))
        cal = W.Segmented(["greg", "jalali"], "jalali" if st["jalali"] else "greg", labels=[tr("Gregorian"), tr("Jalali")])
        cal.changed.connect(lambda v: self._set("jalali", v == "jalali"))
        ap.add(W.kv_grid([("Theme", theme), ("Language", lang), ("Layout direction", direction),
                          ("Density", W.Segmented(["Compact", "Normal"], "Compact")), ("Digits", digits),
                          ("Calendar", cal)], key_w=100))
        g.add(0, ap, _limits_card(self.store))

        sec = W.Card(tr("Encryption and security"), "shield")
        for t, s in (("Database encrypted at rest (AES-256)", "active"), ("Field-level encryption for secrets", "active"),
                     ("Master key in Windows credential store", "active"), ("TLS for all connections", "valid to 2027-02-10"),
                     ("Encrypted backups", "last 02:00 today"), ("Key rotation", "due in 41 days")):
            sec.add(W.wrap(W.hbox(W.icon_label("circle-check", T.SUCCESS), W.label(tr(t)), "stretch",
                                  W.label(tr(s), "Small"), spacing=6)))
        sec.add(W.muted(tr("Exchange secrets are write-only: stored encrypted, never shown or logged. Passwords use Argon2. "
                           "Admin never sees a member password.")),
                W.hbox(W.button(tr("Rotate keys now"), "refresh-cw", on_click=lambda: self.store.log("admin", "rotate keys")),
                       W.button(tr("Backup now"), "download", on_click=lambda: self.store.log("admin", "encrypted backup")),
                       "stretch"))
        self.audit = W.Card(tr("Audit log"), "terminal", W.label(tr("append-only"), "Muted"))
        self.audit_txt = QPlainTextEdit()
        self.audit_txt.setObjectName("Mono")
        self.audit_txt.setReadOnly(True)
        self.audit_txt.setLayoutDirection(Qt.LeftToRight)
        self.audit.add(self.audit_txt)
        g.add(1, sec, self.audit)

        con = W.Card(tr("Connections"), "link")
        url = QLineEdit("https://hub.example.com/hook")
        url.setLayoutDirection(Qt.LeftToRight)
        con.add(W.field(tr("Webhook URL"), W.hbox(url, W.button("", "copy", "Ghost"))),
                W.field(tr("MT5 terminal (admin)"), W.hbox(W.label(tr("connected - demo account")), "stretch",
                                                          W.button(tr("Test")))),
                W.field(tr("Telegram bot"), W.hbox(W.label(ltr("@YourSignalBot")), "stretch", W.button(tr("Send test")))),
                W.field(tr("Push (FCM)"), W.hbox(W.label(tr("configured")), "stretch", W.button(tr("Test")))),
                W.label(tr("All connections healthy (checked 12 s ago)"), color=T.SUCCESS), "stretch")
        g.add(2, con)
        self.refresh("init")

    def _set(self, k, v):
        self.store.settings[k] = v
        self.store.log("admin", f"setting {k}={v}")
        self.win.reapply()

    def refresh(self, topic):
        self.audit_txt.setPlainText("\n".join(f"{t}  {a:<6}  {m}" for t, a, m in self.store.audit[:60]))
