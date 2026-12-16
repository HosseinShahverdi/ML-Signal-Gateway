"""Record every API call; assert migrated writes send the right action+payload and P2 writes raise."""
from __future__ import annotations
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

PERMS = ["users.manage", "billing.manage", "system.content", "strategies.edit", "signals.view"]


class RecordingClient:
    def __init__(self):
        self.calls = []
        self.token = "t"
    def _call(self, action, payload=None, method=None):
        self.calls.append((action, payload, method))
        base = action.split("&")[0]
        if base in ("users_revoke_keys",): return {"ok": True, "n": "2"}
        if base in ("roles_create", "exchanges_add", "announcements_publish", "strategies_save"): return {"ok": True, "id": "7"}
        if base == "invoices_expire": return {"ok": True, "n": "3"}
        if base == "user_key_count": return {"n": "1"}
        if base == "active_sub_count": return {"n": "4"}
        if base == "pending_invoice_count": return {"n": "2"}
        if base == "member_count": return {"n": "5"}
        if base in ("user_autotrade", "code_label", "dataset_get", "strategy_has_active_model"): return {}
        if base in ("expiring_subs", "signal_orders", "deliveries_export", "login_attempts"): return []
        return {"ok": True}
    def settings(self): return []


@pytest.fixture
def eng():
    from app.core.remote_engine import RemoteEngine
    e = RemoteEngine("http://fake.invalid/api.php")
    e.api = RecordingClient()
    e.apply_login({"account": {"id": 1, "username": "admin", "role_id": 1}, "permissions": PERMS,
                   "must_change_password": 0})
    return e


def last(eng): return eng.api.calls[-1]


def test_set_role(eng):
    eng.set_role(2, "Member"); a, p, m = last(eng)
    assert (a, m) == ("users_set_role", "POST") and p == {"id": 2, "role": "Member"}


def test_set_status(eng):
    eng.set_status(2, "banned", "spam"); a, p, m = last(eng)
    assert a == "users_set_status" and p == {"id": 2, "status": "banned", "reason": "spam"} and m == "POST"


def test_kick(eng):
    eng.kick(2, log=False); a, p, m = last(eng)
    assert a == "users_kick" and p == {"id": 2, "log": False}


def test_revoke_keys(eng):
    assert eng.revoke_keys(2) == 2; a, p, m = last(eng)
    assert a == "users_revoke_keys" and p == {"id": 2}


def test_delete_user(eng):
    eng.delete_user(2); a, p, m = last(eng)
    assert a == "users_delete" and p == {"id": 2}


def test_send_message(eng):
    eng.send_message(2, "hi"); a, p, m = last(eng)
    assert a == "users_send_message" and p == {"id": 2, "text": "hi"}


def test_set_restriction(eng):
    eng.set_restriction(2, "max_devices", "3"); a, p, m = last(eng)
    assert a == "users_set_restriction" and p == {"id": 2, "kind": "max_devices", "value": "3"}
    eng.set_restriction(2, "max_devices", None); assert last(eng)[1]["value"] is None


def test_grant_plan(eng):
    eng.grant_plan(2, 1, days=10, source="admin_grant"); a, p, m = last(eng)
    assert a == "users_grant_plan" and p == {"id": 2, "plan_id": 1, "days": 10, "source": "admin_grant"}


def test_set_role_permission(eng):
    eng.set_role_permission(2, "signals.view", True); a, p, m = last(eng)
    assert a == "roles_set_permission" and p == {"role_id": 2, "key": "signals.view", "allowed": True}


def test_create_role(eng):
    assert eng.create_role("VIP") == 7; assert last(eng)[0] == "roles_create"


def test_save_plan(eng):
    eng.save_plan(1, {"price": 19}, strategy_ids={2, 1}); a, p, m = last(eng)
    assert a == "plans_save" and p["id"] == 1 and p["strategy_ids"] == [1, 2]


def test_save_payment_method(eng):
    eng.save_payment_method(1, True, "T...", 20); a, p, m = last(eng)
    assert a == "payment_methods_save" and p == {"id": 1, "enabled": True, "address": "T...", "min_conf": 20}


def test_invoice_action(eng):
    eng.invoice_action("INV-1", "paid", tx="0xabc"); a, p, m = last(eng)
    assert a == "invoices_action" and p == {"ref": "INV-1", "action": "paid", "tx": "0xabc"}


def test_expire_invoices(eng):
    assert eng.expire_invoices() == 3; assert last(eng)[0] == "invoices_expire"


def test_save_exchange(eng):
    eng.save_exchange(1, enabled=True); a, p, m = last(eng)
    assert a == "exchanges_save" and p == {"enabled": True, "id": 1}


def test_add_exchange(eng):
    assert eng.add_exchange("OKX", "spot") == 7; assert last(eng)[1] == {"name": "OKX", "markets": "spot"}


def test_publish_announcement(eng):
    assert eng.publish_announcement("news", "T", "B", "ت", "ب", "all", False, True, None) == 7
    a, p, m = last(eng); assert a == "announcements_publish" and p["title_en"] == "T" and p["pinned"] is True


def test_save_strategy(eng):
    assert eng.save_strategy({"key": "k", "name": "N"}, strategy_id=3) == 7
    a, p, m = last(eng); assert a == "strategies_save" and p["id"] == 3


def test_named_reads(eng):
    assert eng.member_count() == 5
    assert eng.active_sub_count() == 4
    assert eng.pending_invoice_count() == 2
    assert eng.user_key_count(2) == 1
    eng.dataset(1); assert last(eng)[0] == "dataset_get&id=1"
    eng.code_label(1); assert last(eng)[0] == "code_label&id=1"
    eng.user_autotrade(2); assert last(eng)[0] == "user_autotrade&id=2"
    eng.strategy_has_active_model(1); assert last(eng)[0] == "strategy_has_active_model&id=1"
    eng.signal_orders("s1"); assert last(eng)[0] == "signal_orders&id=s1"
    eng.deliveries_export(); assert last(eng)[0] == "deliveries_export"
    eng.login_attempts("alice"); assert last(eng)[0] == "login_attempts&username=alice"
    eng.expiring_subs(7); assert last(eng)[0] == "expiring_subs&days=7"


def test_not_migrated_write_raises(eng):
    for name in ("backup", "rotate_keys", "add_dataset", "register_model", "export_model_bundle",
                 "export_model_onnx", "export_strategy", "import_strategy", "add_exchange_doc",
                 "remove_exchange_doc"):
        with pytest.raises(NotImplementedError):
            getattr(eng, name)()


def test_no_raw_sql_helpers(eng):
    assert not hasattr(eng, "one") or "one" not in eng.__dict__
    from app.core.remote_engine import RemoteEngine
    assert "one" not in RemoteEngine.__dict__ and "q" not in RemoteEngine.__dict__


def test_writes_refresh_screens(eng):
    """engine.py emits a topic after each write so the open screen reloads; RemoteEngine must too."""
    seen = []
    eng.subscribe(seen.append)
    eng.set_status(2, "suspended"); eng.set_role_permission(2, "signals.view", False)
    eng.save_plan(1, {"price": 19}); eng.save_strategy({"key": "k", "name": "N"})
    assert seen == ["users", "users", "plans", "strategies"]
    eng.unsubscribe_all(); eng.kick(2); assert len(seen) == 4


def test_custom_role_sent_by_name(eng):
    eng.set_role(2, "VIP"); assert last(eng)[1] == {"id": 2, "role": "VIP"}


def test_messages_show_text(eng):
    eng.api._call = lambda a, p=None, m=None: [{"created_at": "2026-01-01 00:00:00", "body_enc": "hello"}]
    assert eng.messages_for(2) == [("2026-01-01 00:00:00", "hello")]


def test_expire_invoices_never_breaks_page(eng):
    def boom(*a, **k): raise RuntimeError("unknown action")
    eng.api._call = boom
    assert eng.expire_invoices() == 0
