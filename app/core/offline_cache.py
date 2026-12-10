"""Read-only cache of the last successfully fetched signals (offline mode)."""
from __future__ import annotations
import json, os
from pathlib import Path

def _path():
    d = Path(os.environ.get("PSB_DATA_DIR", Path.home() / ".psb"))
    d.mkdir(parents=True, exist_ok=True)
    return d / "signals_cache.json"

def save(signals):
    try: _path().write_text(json.dumps(signals, ensure_ascii=False), encoding="utf-8")
    except Exception: pass

def load():
    try: return json.loads(_path().read_text(encoding="utf-8"))
    except Exception: return []
