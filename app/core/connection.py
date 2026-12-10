"""Central-server connection settings. Edit connection.json (next to the exe / repo root)."""
from __future__ import annotations
import json, os
from pathlib import Path

def _candidates():
    here = Path(__file__).resolve().parent.parent.parent   # repo root / exe dir
    yield Path(os.environ.get("PSB_CONNECTION", "")) if os.environ.get("PSB_CONNECTION") else None
    yield here / "connection.json"
    yield Path(sys_exe_dir()) / "connection.json"

def sys_exe_dir():
    import sys
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent.parent

def load() -> dict:
    for c in _candidates():
        if c and c.is_file():
            try:
                d = json.loads(c.read_text(encoding="utf-8"))
                if d.get("api_url"):
                    return d
            except Exception:
                pass
    return {}

def api_url() -> str:
    return (os.environ.get("PSB_API_URL") or load().get("api_url") or "").strip()
