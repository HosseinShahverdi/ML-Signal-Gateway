"""ML Signal Gateway - Windows desktop program (Admin console / restricted PC client).

Usage:
    python -m app                      # admin console with animated logo intro
    python -m app --client             # restricted PC client (PC trader)
    python -m app --lang fa --theme light
    python -m app --no-intro
    python -m app --screenshots out/   # render every screen to PNG (QA)
"""
from __future__ import annotations

import argparse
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
    ap = argparse.ArgumentParser(prog="ml-signal-gateway")
    ap.add_argument("--client", action="store_true", help="restricted PC client mode")
    ap.add_argument("--lang", choices=["en", "fa"])
    ap.add_argument("--theme", choices=["system", "light", "dark"])
    ap.add_argument("--no-intro", action="store_true")
    ap.add_argument("--screenshots", metavar="DIR")
    args = ap.parse_args(argv)

    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("ML Signal Gateway")
    app.setOrganizationName("PSB Enterprise")
    _load_fonts()

    from .core.store import Store
    from .ui.shell import MainWindow, apply_appearance

    store = Store()
    if args.lang:
        store.settings["lang"] = args.lang
    if args.theme:
        store.settings["theme"] = args.theme
    apply_appearance(app, store)

    if args.screenshots:
        from .tools.screens import capture_all
        return capture_all(app, store, Path(args.screenshots), client=args.client)

    win = MainWindow(store, client_mode=args.client)
    if args.no_intro:
        win.show()
    else:
        from .ui.splash import SplashIntro
        splash = SplashIntro()

        def reveal():
            win.show()
            win.raise_()
            win.activateWindow()
            QTimer.singleShot(60, win.play_logo_fly_in)
        splash.finished.connect(reveal)
        splash.start()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
