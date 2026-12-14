"""Central-server connection settings."""
from __future__ import annotations
import json, os, sys
from pathlib import Path

def user_config_path() -> Path:
    d = Path(os.environ.get("PSB_DATA_DIR", Path(os.environ.get("APPDATA", Path.home())) / "PSB"))
    d.mkdir(parents=True, exist_ok=True)
    return d / "connection.json"

def _bundled() -> Path:
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
        for c in (base / "connection.json", base / "_internal" / "connection.json"):
            if c.is_file():
                return c
        return base / "connection.json"
    return Path(__file__).resolve().parent.parent.parent / "connection.json"

def _valid(u):
    u = (u or "").strip()
    return bool(u) and "YOUR-DOMAIN" not in u and "YOUR-HOST" not in u

def load() -> dict:
    for c in (user_config_path(), _bundled()):
        try:
            if c.is_file():
                d = json.loads(c.read_text(encoding="utf-8"))
                if _valid(d.get("api_url")):
                    return d
        except Exception:
            pass
    return {}

def _normalize(u: str) -> str:
    u = (u or "").strip().rstrip("/")
    if not u:
        return ""
    if "api.php" not in u:
        u += "/api.php"
    return u

def api_url() -> str:
    return _normalize(os.environ.get("PSB_API_URL") or load().get("api_url") or "")

def save_api_url(url: str) -> None:
    p = user_config_path()
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    d["api_url"] = _normalize(url)
    p.write_text(json.dumps(d, indent=2), encoding="utf-8")