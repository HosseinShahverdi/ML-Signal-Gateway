"""Sign-in, first-run setup, join with access code, forced password change."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QLabel, QLineEdit, QVBoxLayout

from ..core import tokens as T
from ..core.engine import AuthError, Engine
from ..core.i18n import tr
from . import widgets as W

ASSETS = Path(__file__).resolve().parent.parent / "assets"


class _Base(QDialog):
    def __init__(self, title: str, subtitle: str = ""):
        super().__init__()
        self.setWindowTitle(f"PSB - {title}")
        self.setMinimumWidth(380)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(28, 24, 28, 24)
        self.lay.setSpacing(10)
        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        tile = QPixmap(str(ASSETS / "logo_transparent.png")).scaledToHeight(150, Qt.SmoothTransformation)
        tile.setDevicePixelRatio(2.0)
        logo.setPixmap(tile)
        logo.setStyleSheet("background:#FFFFFF; border-radius:10px; padding:10px;")
        self.lay.addWidget(logo)
        h = W.label(title, "H2")
        h.setAlignment(Qt.AlignCenter)
        self.lay.addWidget(h)
        if subtitle:
            s = W.muted(subtitle)
            s.setAlignment(Qt.AlignCenter)
            self.lay.addWidget(s)
        self.err = W.label("", color=T.DANGER, wrap_=True)
        self.err.hide()

    def field(self, caption: str, password: bool = False, ltr: bool = True) -> QLineEdit:
        e = QLineEdit()
        if password:
            e.setEchoMode(QLineEdit.Password)
        if ltr:
            e.setLayoutDirection(Qt.LeftToRight)
        e.setMinimumHeight(30)
        self.lay.addWidget(W.field(caption, e))
        return e

    def fail(self, msg: str) -> None:
        self.err.setText(tr(msg))
        self.err.show()


class SetupDialog(_Base):
    """First run: create the admin account."""

    def __init__(self, eng: Engine):
        super().__init__(tr("Welcome to PSB"), tr("First run: create the admin account. Keep this password safe."))
        self.eng = eng
        self.u = self.field(tr("Admin username"))
        self.u.setText("admin")
        self.n = self.field(tr("Display name"), ltr=False)
        self.p1 = self.field(tr("Password (8+ characters)"), True)
        self.p2 = self.field(tr("Repeat password"), True)
        self.lay.addWidget(self.err)
        self.lay.addWidget(W.button(tr("Create admin and continue"), "check", "Primary", self.ok))

    def ok(self):
        if self.p1.text() != self.p2.text():
            return self.fail("Passwords do not match")
        try:
            self.eng.create_account(self.u.text(), self.n.text() or self.u.text(), "Admin", self.p1.text())
        except ValueError as e:
            return self.fail(str(e))
        self.accept()


class LoginDialog(_Base):
    def __init__(self, eng: Engine, on_lang=None):
        super().__init__(tr("Sign in"), tr("Admin and PC traders sign in here."))
        self.eng = eng
        self.server = self.field(tr("PSB server address (PC traders; empty on the admin PC)"))
        self.server.setPlaceholderText("203.0.113.25:8765")
        self.server.setText(eng.setting("client.server_url"))
        self.server.parentWidget().setVisible(bool(eng.setting("client.server_url")) or not eng.has_admin())
        self.u = self.field(tr("Username"))
        self.p = self.field(tr("Password or one-time login code"), True)
        self.p.returnPressed.connect(self.ok)
        self.lay.addWidget(self.err)
        self.lay.addWidget(W.button(tr("Sign in"), "log-out", "Primary", self.ok))
        self.lay.addWidget(W.button(tr("Join with an access code"), "key-round", "Ghost", self.join))
        self.lay.addWidget(W.button(tr("Connect to a PSB server"), "wifi", "Ghost",
                                    lambda: self.server.parentWidget().setVisible(True)))
        if on_lang:
            seg = W.Segmented(["en", "fa"], eng.setting("ui.lang", "en"), labels=["EN", "فا"])
            seg.changed.connect(lambda l: (on_lang(l), self.done(2)))
            self.lay.addWidget(seg, alignment=Qt.AlignCenter)
        self.u.setFocus()

    def ok(self):
        url = self.server.text().strip()
        if url:
            from ..services.net import NetError
            from ..services.remote import RemoteClient
            from ..core.engine import Session
            cli = RemoteClient(url)
            try:
                r = cli.login(self.u.text().strip(), self.p.text())
            except NetError as e:
                return self.fail(str(e))
            a = r["account"]
            self.eng.remote = cli
            self.eng.session = Session(a["id"], a["username"], a["display_name"], a["role"], set(r["permissions"]))
            self.eng.set_setting("client.server_url", url, log=False)
            self.must_change = r.get("must_change_password", False)
            return self.accept()
        try:
            self.eng.login(self.u.text(), self.p.text())
        except AuthError as e:
            return self.fail(str(e))
        self.eng.remote = None
        self.must_change = self.eng.must_change_password()
        self.accept()

    def join(self):
        if self.server.text().strip():
            return self.fail("Joining with a code is done on the admin PC or in the mobile app. Ask your admin for "
                             "a username and one-time code.")
        d = JoinDialog(self.eng)
        if d.exec() == QDialog.Accepted:
            self.u.setText(d.username)
            self.fail("Account created. Sign in now." if d.status == "active" else
                      "Account created. Wait for the admin to approve it, then sign in.")
            self.err.setStyleSheet(f"color:{T.SUCCESS};")


class JoinDialog(_Base):
    def __init__(self, eng: Engine):
        super().__init__(tr("Join with an access code"), tr("Type the code your admin gave you, e.g. 7KQ-4M9-X2P."))
        self.eng = eng
        self.c = self.field(tr("Access code"))
        self.u = self.field(tr("Choose a username"))
        self.n = self.field(tr("Display name"), ltr=False)
        self.p1 = self.field(tr("Password (8+ characters)"), True)
        self.p2 = self.field(tr("Repeat password"), True)
        self.lay.addWidget(self.err)
        self.lay.addWidget(W.button(tr("Create account"), "check", "Primary", self.ok))
        self.status, self.username = "", ""

    def ok(self):
        if self.p1.text() != self.p2.text():
            return self.fail("Passwords do not match")
        try:
            self.status = self.eng.join_with_code(self.c.text(), self.u.text(), self.n.text(), self.p1.text())
        except ValueError as e:
            return self.fail(str(e))
        self.username = self.u.text().strip()
        self.accept()


class ChangePasswordDialog(_Base):
    def __init__(self, eng: Engine, forced: bool = True):
        super().__init__(tr("Set a new password"), tr("You signed in with a one-time code. Choose a new password.")
                         if forced else "")
        self.eng = eng
        self.old = None if forced else self.field(tr("Current password"), True)
        self.p1 = self.field(tr("New password (8+ characters)"), True)
        self.p2 = self.field(tr("Repeat password"), True)
        self.lay.addWidget(self.err)
        self.lay.addWidget(W.button(tr("Save password"), "check", "Primary", self.ok))

    def ok(self):
        if self.p1.text() != self.p2.text():
            return self.fail("Passwords do not match")
        old = None if self.old is None else self.old.text()
        try:
            if getattr(self.eng, "remote", None):
                self.eng.remote.change_password(self.p1.text(), old)
            else:
                self.eng.change_password(self.p1.text(), old)
        except Exception as e:  # noqa: BLE001
            return self.fail(str(e))
        self.accept()


class ChooseRoleDialog(_Base):
    """First run on a new PC: admin server, or a PC trader connecting to an admin's server."""

    def __init__(self):
        super().__init__(tr("Welcome to PSB"), tr("How will this PC be used?"))
        self.choice = None
        self.lay.addWidget(W.button(tr("Admin: this PC runs the PSB server"), "shield", "Primary", lambda: self._pick("admin")))
        self.lay.addWidget(W.button(tr("PC trader: connect to my admin's PSB server"), "monitor", "",
                                    lambda: self._pick("client")))

    def _pick(self, c):
        self.choice = c
        self.accept()


def sign_in(eng: Engine, on_lang) -> bool:
    """Runs setup (first run), login and forced password change. Returns False if cancelled."""
    if not eng.has_admin() and not eng.setting("client.server_url"):
        ch = ChooseRoleDialog()
        if ch.exec() != QDialog.Accepted:
            return False
        if ch.choice == "admin" and SetupDialog(eng).exec() != QDialog.Accepted:
            return False
    while True:
        d = LoginDialog(eng, on_lang)
        r = d.exec()
        if r == 2:      # language changed: rebuild the dialog in the new language
            continue
        if r != QDialog.Accepted:
            return False
        break
    if getattr(d, "must_change", False):
        if ChangePasswordDialog(eng).exec() != QDialog.Accepted:
            if getattr(eng, "remote", None):
                eng.remote.logout()
                eng.session = None
            else:
                eng.logout()
            return False
    return True
