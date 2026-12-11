"""Central-server connection settings.

Read order: PSB_API_URL env -> user config (writable) -> bundled connection.json -> repo root.
The admin can view/change the server URL in Settings > Server connection (saved to user config).
"""
from __future__ import annotations
import json, os, sys
from pathlib import Path


def user_config_path() -> Path:
    d = Path(os.environ.get("PSB_DATA_DIR", Path(os.environ.get("APPDATA", Path.home())) / "PSB"))
    d.mkdir(parents=True, exist_ok=True)
    return d / "connection.json"


def _bundled() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent / "connection.json"
    return Path(__file__).resolve().parent.parent.parent / "connection.json"


def load() -> dict:
    for c in (user_config_path(), _bundled()):
        try:
            if c.is_file():
                d = json.loads(c.read_text(encoding="utf-8"))
                if d.get("api_url"):
                    return d
        except Exception:
            pass
    return {}


def api_url() -> str:
    return (os.environ.get("PSB_API_URL") or load().get("api_url") or "").strip()


def save_api_url(url: str) -> None:
    p = user_config_path()
    d = {}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    d["api_url"] = url.strip()
    p.write_text(json.dumps(d, indent=2), encoding="utf-8")
