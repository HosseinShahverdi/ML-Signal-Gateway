"""Sign-in against the central server. No local accounts, no server-address prompt."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QLabel, QLineEdit, QVBoxLayout

from ..core import tokens as T
from ..core.api import ApiError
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


class LoginDialog(_Base):
    def __init__(self, eng, on_lang=None):
        super().__init__(tr("Sign in"), tr("Sign in to your PSB server."))
        self.eng = eng
        self.u = self.field(tr("Username"))
        self.p = self.field(tr("Password"), True)
        self.p.returnPressed.connect(self.ok)
        self.lay.addWidget(self.err)
        self.lay.addWidget(W.button(tr("Sign in"), "log-out", "Primary", self.ok))
        self.lay.addWidget(W.button(tr("Create account"), "user-plus", "Ghost", self._signup))
        if on_lang:
            seg = W.Segmented(["en", "fa"], eng.setting("ui.lang", "en"), labels=["EN", "فا"])
            seg.changed.connect(lambda l: (on_lang(l), self.done(2)))
            self.lay.addWidget(seg, alignment=Qt.AlignCenter)
        self.u.setFocus()

    def ok(self):
        try:
            r = self.eng.api.login(self.u.text().strip(), self.p.text())
        except ApiError as e:
            return self.fail(str(e))
        self.eng.apply_login(r)
        self.must_change = self.eng.must_change
        self.accept()

    def _signup(self):
        d = RegisterDialog(self.eng)
        if d.exec() == QDialog.Accepted:
            self.must_change = self.eng.must_change
            self.accept()


class RegisterDialog(_Base):
    """Public self-registration for regular (Member) users. Admins are never created here."""
    def __init__(self, eng):
        super().__init__(tr("Create account"), tr("Register to view trading signals."))
        self.eng = eng
        self.u = self.field(tr("Username"))
        self.dn = self.field(tr("Display name (optional)"))
        self.p1 = self.field(tr("Password (8+ characters)"), True)
        self.p2 = self.field(tr("Repeat password"), True)
        self.lay.addWidget(self.err)
        self.lay.addWidget(W.button(tr("Register"), "check", "Primary", self.ok))

    def ok(self):
        if self.p1.text() != self.p2.text():
            return self.fail("Passwords do not match")
        try:
            r = self.eng.api.register(self.u.text().strip(), self.p1.text(), self.dn.text().strip() or None)
        except ApiError as e:
            return self.fail(str(e))
        self.eng.apply_login(r)
        self.accept()


class ChangePasswordDialog(_Base):
    def __init__(self, eng, forced: bool = True):
        super().__init__(tr("Set a new password"), tr("Choose a new password.") if forced else "")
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
            self.eng.change_password(self.p1.text(), old)
        except Exception as e:  # noqa: BLE001
            return self.fail(str(e))
        self.accept()


def sign_in(eng, on_lang) -> bool:
    while True:
        d = LoginDialog(eng, on_lang)
        r = d.exec()
        if r == 2:
            continue
        if r != QDialog.Accepted:
            return False
        break
    if getattr(d, "must_change", False):
        if ChangePasswordDialog(eng).exec() != QDialog.Accepted:
            eng.logout()
            return False
    return True


class ServerSetupDialog(_Base):
    """One-time server registration (also editable later in Settings > Server connection)."""
    def __init__(self):
        super().__init__(tr("Connect to PSB server"), tr("Enter the central server API address."))
        self.url = ""
        self.f = self.field(tr("Server API URL"))
        self.f.setPlaceholderText("https://your-host/psb/api.php")
        self.lay.addWidget(self.err)
        self.lay.addWidget(W.button(tr("Save and continue"), "check", "Primary", self.ok))

    def ok(self):
        from ..core import connection as _conn
        u = self.f.text().strip()
        if not u.startswith("http"):
            return self.fail("Enter a valid http(s) URL")
        _conn.save_api_url(u)
        self.url = u
        self.accept()
