"""HTTP client for the central PHP API (server/api.php). No local database."""
from __future__ import annotations
import json, urllib.request, urllib.error
from urllib.parse import quote

class ApiError(Exception):
    pass

class ApiClient:
    def __init__(self, base_url: str):
        self.base = base_url.rstrip("?")
        self.token = None

    def _call(self, action: str, payload=None, method=None):
        url = self.base + ("&" if "?" in self.base else "?") + "action=" + action
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method or ("POST" if data else "GET"))
        req.add_header("Content-Type", "application/json")
        if self.token:
            req.add_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode()).get("error", str(e))
            except Exception:
                msg = str(e)
            raise ApiError(msg) from None
        except Exception as e:
            raise ApiError("cannot reach server: %s" % e) from None

    def login(self, u, p):
        r = self._call("login", {"username": u, "password": p})
        self.token = r["token"]
        return r
    def register(self, u, p, display_name=None):
        r = self._call("register", {"username": u, "password": p, "display_name": display_name or u})
        self.token = r["token"]
        return r
    def me(self): return self._call("me")
    def logout(self): return self._call("logout", {})
    def signals(self, limit=200, since=None):
        url = "signals&limit=%d" % limit
        if since: url += "&since=" + quote(str(since))
        return self._call(url)
    def signal(self, sid): return self._call("signal&id=" + quote(str(sid)))
    def strategies(self, active_only=False):
        return self._call("strategies" + ("&active_only=1" if active_only else ""))
    def users(self, status=None, search=""):
        url = "users"
        if status: url += "&status=" + quote(str(status))
        if search: url += "&search=" + quote(str(search))
        return self._call(url)
    def plans(self): return self._call("plans")
    def settings(self): return self._call("settings")
    def setting_set(self, k, v): return self._call("setting_set", {"key": k, "value": v})
    def signal_status(self, sid, st, reason=None, result_r=None):
        return self._call("signal_status", {"id": sid, "status": st, "reason": reason, "result_r": result_r})
    def invoice_paid(self, iid, tx=None): return self._call("invoice_paid", {"id": iid, "tx_hash": tx})
    def password(self, new, old=None): return self._call("password", {"new": new, "old": old})
    def audit_rows(self, limit=200, target=None):
        url = "audit_list&limit=%d" % limit
        if target: url += "&target=" + quote(str(target))
        return self._call(url)
