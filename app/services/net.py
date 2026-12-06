"""Small HTTP helpers (stdlib only), with timeouts and readable errors."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

UA = "PSB-ML-Signal-Gateway"


class NetError(Exception):
    pass


def request(method: str, url: str, data: Any = None, headers: dict | None = None, timeout: float = 10,
            raw: bool = False) -> Any:
    h = {"User-Agent": UA, **(headers or {})}
    body = None
    if data is not None:
        if isinstance(data, (bytes, bytearray)):
            body = bytes(data)
        elif isinstance(data, str):
            body = data.encode()
        else:
            body = json.dumps(data).encode()
            h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            content = r.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:300]
        raise NetError(f"HTTP {e.code}: {detail}") from e
    except urllib.error.URLError as e:
        raise NetError(f"Cannot reach {urllib.parse.urlparse(url).netloc}: {e.reason}") from e
    except TimeoutError as e:
        raise NetError(f"Timed out reaching {urllib.parse.urlparse(url).netloc}") from e
    if raw:
        return content
    try:
        return json.loads(content)
    except ValueError:
        return content.decode(errors="replace")


def get(url: str, **kw) -> Any:
    return request("GET", url, **kw)


def post(url: str, data: Any = None, **kw) -> Any:
    return request("POST", url, data, **kw)
