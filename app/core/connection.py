"""Central-server connection settings.

Bundled connection.json (next to exe / _internal) = release default.
%APPDATA%\\PSB\\connection.json = user override, written ONLY when the user changes the URL
(Settings > Server connection or ServerSetupDialog); marked {"override": true}.
Read order: env PSB_API_URL > user override > bundled default.
"""
from __future__ import annotations
import json, logging, os, sys, time
from pathlib import Path

LOG = logging.getLogger("psb")


def user_config_path() -> Path:
    d = Path(os.environ.get("PSB_DATA_DIR", Path(os.environ.get("APPDATA", Path.home())) / "PSB"))
    d.mkdir(parents=True, exist_ok=True)
    return d / "connection.json"


def bundled_path() -> Path:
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


def _normalize(u: str) -> str:
    u = (u or "").strip().rstrip("/")
    if not u:
        return ""
    if "api.php" not in u:
        u += "/api.php"
    return u


def _read(p: Path):
    try:
        if p.is_file():
            d = json.loads(p.read_text(encoding="utf-8"))
            if _valid(d.get("api_url")):
                return d
    except Exception:
        pass
    return None


def source():
    """Return (kind, path) where kind is 'env' | 'user' | 'bundled'."""
    if os.environ.get("PSB_API_URL"):
        return "env", "PSB_API_URL"
    u = _read(user_config_path())
    if u and u.get("override"):
        return "user", str(user_config_path())
    return "bundled", str(bundled_path())


def load() -> dict:
    kind, _ = source()
    if kind == "env":
        return {"api_url": os.environ["PSB_API_URL"]}
    if kind == "user":
        return _read(user_config_path()) or {}
    return _read(bundled_path()) or {}


def api_url() -> str:
    return _normalize(load().get("api_url") or "")


def bundled_url() -> str:
    d = _read(bundled_path()) or {}
    return _normalize(d.get("api_url") or "")


def save_api_url(url: str) -> None:
    p = user_config_path()
    d = {"api_url": _normalize(url), "override": True, "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    p.write_text(json.dumps(d, indent=2), encoding="utf-8")


def reset_to_default() -> str:
    """Delete the user override; return the bundled default URL."""
    try:
        user_config_path().unlink()
    except FileNotFoundError:
        pass
    except Exception:
        LOG.exception("could not remove user connection override")
    return bundled_url()


def healthy(url: str, timeout: float = 4.0) -> bool:
    """Quick reachability check of api.php?action=health (short timeout so startup never hangs)."""
    import urllib.request
    u = _normalize(url)
    if not u:
        return False
    try:
        with urllib.request.urlopen(u + ("&" if "?" in u else "?") + "action=health", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False
