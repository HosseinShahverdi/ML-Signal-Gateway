"""PSB - ML Signal Gateway: Windows desktop program (Admin console / restricted PC client).

Usage:
    python -m app                      # intro, sign-in, then the console for your role
    python -m app --no-intro
    python -m app --data DIR           # use another data folder (default: %APPDATA%\\PSB\\MLSignalGateway)
    python -m app --screenshots out/   # QA: build a scratch database through the real pipeline, render every screen
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

ASSETS = Path(__file__).resolve().parent / "assets"


def _load_fonts() -> None:
    for f in (ASSETS / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="psb-gateway")
    ap.add_argument("--no-intro", action="store_true")
    ap.add_argument("--data", metavar="DIR")
    ap.add_argument("--lang", choices=["en", "fa"])
    ap.add_argument("--theme", choices=["system", "light", "dark"])
    ap.add_argument("--screenshots", metavar="DIR")
    args = ap.parse_args(argv)
    if args.data:
        os.environ["PSB_DATA_DIR"] = args.data

    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("PSB")
    app.setOrganizationName("PSB Enterprise")
    app.setQuitOnLastWindowClosed(False)
    _load_fonts()

    if args.screenshots:
        from .tools.screens import capture_all
        return capture_all(app, Path(args.screenshots), lang=args.lang or "en", theme=args.theme or "dark")

    from .core.engine import VERSION
    from .core.connection import api_url
    from .core.remote_engine import RemoteEngine
    from .ui import auth
    from .ui.shell import MainWindow, apply_appearance

    from .core import bootstrap
    bootstrap.setup_logging()
    from PySide6.QtWidgets import QMessageBox
    bootstrap.install_excepthook(lambda msg: QMessageBox.critical(None, "PSB startup error", msg))
    _mutex = bootstrap.single_instance()
    if _mutex is None:
        QMessageBox.information(None, "PSB", "PSB is already running.")
        return 0
    for note in bootstrap.check_prereqs():
        bootstrap.LOG.warning(note)

    from .core import connection as _conn
    url = api_url()
    _kind, _path = _conn.source()
    bootstrap.LOG.info("API URL %s from %s (%s)", url, _kind, _path)
    state_note = {"toast": None}
    if _kind == "user" and url:
        # stale override from an old build? fall back to the bundled URL for this run (the file is kept)
        _bundled = _conn.bundled_url()
        if _bundled and _bundled != url and not _conn.healthy(url) and _conn.healthy(_bundled):
            bootstrap.LOG.warning("saved API URL unreachable; using bundled %s", _bundled)
            url = _bundled
            state_note["toast"] = "Saved server unreachable; using the bundled server URL."
    if not url:
        from PySide6.QtWidgets import QDialog
        from .ui.auth import ServerSetupDialog
        d = ServerSetupDialog()
        if d.exec() != QDialog.Accepted or not getattr(d, "url", ""):
            return 1
        url = d.url
    eng = RemoteEngine(url)
    if args.lang:
        eng.set_setting("ui.lang", args.lang, log=False)
    if args.theme:
        eng.set_setting("ui.theme", args.theme, log=False)
    apply_appearance(app, eng)
    state: dict = {}

    def on_lang(lang: str) -> None:
        eng.set_setting("ui.lang", lang, log=False)
        apply_appearance(app, eng)

    def open_console(first: bool) -> None:
        if not auth.sign_in(eng, on_lang):
            app.quit()
            return
        from .services.hub import Services
        # Always-online: no local server / feed / paybot. MT5 (if configured) stays on this PC.
        try:
            svc = Services(eng, admin=False)
            svc.start()
            win = MainWindow(eng, svc)
        except Exception as e:
            bootstrap.LOG.exception("console startup failed")
            QMessageBox.critical(None, "PSB startup error", str(e))
            app.quit()
            return
        state["win"], state["svc"] = win, svc

        def signed_out():
            if getattr(svc, "client", None) is not None:
                svc.client.stop()
            svc.stop()
            win.hide()
            win.deleteLater()
            QTimer.singleShot(0, lambda: open_console(False))
        win.signed_out.connect(signed_out)
        win.show()
        if state_note["toast"]:
            from .core.i18n import tr
            win.toast(tr(state_note["toast"]), ms=6000)
        win.raise_()
        win.activateWindow()
        if first and not args.no_intro:
            QTimer.singleShot(60, win.play_logo_fly_in)
        if eng.flag("update.auto_check"):
            from .ui.tasks import run_async
            run_async(svc.updater.check, lambda r, e: r and r.get("available") and win.show_update_banner(r["version"]))
        app.setQuitOnLastWindowClosed(True)

    if args.no_intro:
        QTimer.singleShot(0, lambda: open_console(True))
    else:
        from .ui.splash import SplashIntro
        splash = SplashIntro(version=f"v{VERSION}")
        splash.finished.connect(lambda: open_console(True))
        splash.start()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
