"""Launch gate (v1.1.0): default-admin bootstrap, no admin sign-up, last-admin protection,
RBAC on the remote API, webhook HMAC + de-duplication, updater check, HTTP 401/403."""
import hashlib
import hmac
import json
import time

import pytest

from app.core.engine import AuthError, Engine


@pytest.fixture()
def eng(tmp_path, monkeypatch):
    monkeypatch.setenv("PSB_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("PSB_ADMIN_USER", raising=False)
    monkeypatch.delenv("PSB_ADMIN_PASSWORD", raising=False)
    return Engine(tmp_path)


def _admin(eng):
    eng.bootstrap_default_admin()
    eng.login("admin", "PSB-Admin-2026")


def _strategy(eng, key="pairs"):
    sid = eng.save_strategy(dict(key=key, name=key.title(), market="forex", style="swing", entry_type="limit",
                                 expiry_max_pct=0.15, expiry_max_age_min=120, min_score=40,
                                 execution_venue="mt5_admin"))
    body = json.dumps({"secret": eng.secret("webhook.secret"), "strategy": key, "symbol": "X", "side": "buy",
                       "price": 2, "sl": 1, "tp": 3, "test": True}).encode()
    assert eng.handle_webhook(body)["code"] == 200
    eng.set_strategy_status(sid, "active")
    return sid


def test_default_admin_bootstrap_rotation_and_last_admin(eng):
    assert not eng.has_admin()
    user, pw = eng.bootstrap_default_admin()
    assert user == "admin" and eng.has_admin()
    s = eng.login(user, pw)
    assert s.is_admin and eng.must_change_password()      # forced change on first sign-in
    eng.change_password("Boss-pass-123")
    eng.create_account("boss", "Boss", "Admin", "Boss-pass-999")
    default_id = eng.one("SELECT id FROM accounts WHERE username = 'admin'")["id"]
    eng.logout()
    eng.login("boss", "Boss-pass-999")
    eng.delete_user(default_id)                           # delete the default admin
    assert eng.has_admin()
    boss = eng.session.account_id
    with pytest.raises(ValueError):
        eng.set_role(boss, "Member")                      # last admin: no demote
    with pytest.raises(ValueError):
        eng.set_status(boss, "suspended")                 # last admin: no suspend
    with pytest.raises(ValueError):
        eng.delete_user(boss)                             # no self-delete
    with pytest.raises(ValueError):
        eng.bootstrap_default_admin()                     # cannot re-seed while an admin exists


def test_bootstrap_env_override(eng, monkeypatch):
    monkeypatch.setenv("PSB_ADMIN_USER", "root")
    monkeypatch.setenv("PSB_ADMIN_PASSWORD", "Env-pass-123")
    u, p = eng.bootstrap_default_admin()
    assert (u, p) == ("root", "Env-pass-123")
    assert eng.login("root", "Env-pass-123").is_admin


def test_no_admin_signup_paths(eng):
    _admin(eng)
    with pytest.raises(ValueError):
        eng.generate_code("evil", "Admin", 1, 7)          # codes can never create admins
    from app.core import security
    code = security.new_access_code()                     # even a hand-crafted Admin code row fails
    eng.x("INSERT INTO access_codes (code_hash, code_enc, label, role_id, max_uses, expires_at) "
          "VALUES (?, ?, 'x', 1, 5, '2999-01-01T00:00:00Z')",
          (security.code_lookup_hash(code), eng.enc(code, "access_codes.code_enc")))
    with pytest.raises(ValueError):
        eng.join_with_code(code, "mallory", "M", "some-pass-123")
    eng.create_account("mem", "Mem", "Member", "member-pass-1")
    e2 = Engine(eng.dir)
    e2.login("mem", "member-pass-1")
    assert not e2.session.is_admin
    with pytest.raises(ValueError):
        e2.create_account("mallory2", "M", "Admin", "some-pass-123")


def test_admin_cannot_login_remotely(eng):
    _admin(eng)
    with pytest.raises(AuthError):
        eng.api_login("admin", "PSB-Admin-2026")


def test_rbac_remote_api_gates(eng):
    _admin(eng)
    code = eng.create_pc_access("trader", None, "", ["signals"], 1)
    r = eng.api_login("trader", code)
    aid = eng.api_account(r["token"])
    sess = eng._session_for(eng.one("SELECT * FROM accounts WHERE id = ?", (aid,)))
    assert not sess.is_admin
    for admin_perm in ("users.manage", "codes.manage", "billing.manage", "models.manage",
                       "system.risk", "system.kill", "signals.manage"):
        assert admin_perm not in sess.permissions
    # per-user override grants the signals panel even if the role loses it (by design)
    rid = eng.role_id("PC trader")
    eng.set_role_permission(rid, "signals.view", False)
    eng.set_role_permission(rid, "pc.panel.signals", False)
    assert isinstance(eng.api_signals(aid), list)
    # a Member without overrides: removing the role permission must block the API
    eng.create_account("mem2", "M", "Member", "member-pass-2")
    r2 = eng.api_login("mem2", "member-pass-2")
    aid2 = eng.api_account(r2["token"])
    mrid = eng.role_id("Member")
    eng.set_role_permission(mrid, "signals.view", False)
    with pytest.raises(PermissionError):
        eng.api_signals(aid2)
    eng.set_role_permission(mrid, "signals.view", True)
    assert isinstance(eng.api_signals(aid2), list)
    eng.set_role_permission(mrid, "autotrade.exchange", False)
    with pytest.raises(PermissionError):
        eng.api_save_autotrade(aid2, {"enabled": 1})
    with pytest.raises(PermissionError):
        eng.api_report_order(aid2, {"signal_id": "s", "symbol": "X", "side": "buy"})


def test_webhook_hmac_dedup_and_bad_secret(eng):
    _admin(eng)
    _strategy(eng)
    secret = eng.secret("webhook.secret")
    d = {"strategy": "pairs", "symbol": "XAUUSD", "side": "buy", "price": 2650.5, "sl": 2640, "tp": 2670,
         "time": str(time.time())}
    body = json.dumps(d).encode()
    sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    r = eng.handle_webhook(body, sig)                     # HMAC header, no secret in body
    assert r["code"] == 200 and r["id"] and r["executed"]
    r2 = eng.handle_webhook(body, sig)
    assert r2["id"] == r["id"] and "duplicate" in r2["reason"]
    assert eng.handle_webhook(body, "0" * 64)["code"] == 401
    assert eng.handle_webhook(json.dumps({**d, "secret": "wrong"}).encode())["code"] == 401
    eng.on_price("XAUUSD", 2650.4)
    eng.on_price("XAUUSD", 2671)
    assert eng.signal(r["id"])["status"] == "tp_hit"


def test_updater_check_version_and_assets(eng, monkeypatch):
    from app.services import updater as U
    _admin(eng)
    up = U.Updater(eng, "1.0.0")
    rel = {"tag_name": "v9.9.9", "body": "notes",
           "assets": [{"name": "PSB-Gateway-Setup-9.9.9.exe", "url": "https://x/exe"},
                      {"name": "PSB-Gateway-Windows-9.9.9.zip", "url": "https://x/zip"},
                      {"name": "SHA256SUMS.txt", "url": "https://x/sums"}],
           "zipball_url": "https://x/src"}
    monkeypatch.setattr(U, "get", lambda *a, **k: rel)
    r = up.check()
    assert r["available"] and r["version"] == "9.9.9"
    assert r["asset"]["name"] == "PSB-Gateway-Windows-9.9.9.zip"   # updater picks the zip, not the installer
    assert U.parse_version("v1.2") < U.parse_version("1.2.1") <= U.parse_version("v1.2.1")


def test_http_401_for_admin_and_403_for_missing_permission(eng):
    from app.services.net import NetError, get, post
    from app.services.server import GatewayServer
    _admin(eng)
    srv = GatewayServer(0, lambda fn: fn(), eng)
    srv.port = 18781
    assert srv.start()
    try:
        with pytest.raises(NetError) as ei:
            post("http://127.0.0.1:18781/api/login", {"username": "admin", "password": "PSB-Admin-2026"})
        assert "401" in str(ei.value)
        code = eng.create_pc_access("t9", None, "", ["signals"], 1)
        tok = post("http://127.0.0.1:18781/api/login", {"username": "t9", "password": code})["token"]
        me = get("http://127.0.0.1:18781/api/me", headers={"Authorization": f"Bearer {tok}"})
        assert me["account"]["role"] == "PC trader" and "users.manage" not in me["permissions"]
        eng.create_account("m9", "M", "Member", "member-pass-9")
        tok = post("http://127.0.0.1:18781/api/login", {"username": "m9", "password": "member-pass-9"})["token"]
        eng.set_role_permission(eng.role_id("Member"), "signals.view", False)
        with pytest.raises(NetError) as ei2:
            get("http://127.0.0.1:18781/api/signals", headers={"Authorization": f"Bearer {tok}"})
        assert "403" in str(ei2.value)
    finally:
        srv.stop()
