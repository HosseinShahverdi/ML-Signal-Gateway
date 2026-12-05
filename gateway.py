"""Launcher used by PyInstaller and double-click runs."""
from app.main import main

if __name__ == "__main__":
    raise SystemExit(main())
