"""Define or reset an admin directly in the server database (run on the server PC, offline).

    python tools/make_admin.py --username boss --password "S3cure-pass!"
    python tools/make_admin.py --data "%APPDATA%\\PSB\\MLSignalGateway" --username boss --password "..."

The account must change its password at first sign-in unless --no-force-change is given.
This is the only supported way to create an admin besides the default first-run account and
the admin console (Users > Add user). There is no admin sign-up.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import security                      # noqa: E402
from app.core.engine import Engine                 # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Define/reset an admin in the PSB database")
    ap.add_argument("--data", metavar="DIR", default=None, help="data folder (default: %%APPDATA%%\\PSB\\MLSignalGateway)")
    ap.add_argument("--username", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--no-force-change", action="store_true")
    a = ap.parse_args()
    if len(a.password) < 8:
        raise SystemExit("Password must be at least 8 characters")
    eng = Engine(Path(a.data) if a.data else None)
    username = a.username.strip().lstrip("@")
    force = 0 if a.no_force_change else 1
    row = eng.one("SELECT id FROM accounts WHERE username = ?", (username,))
    if row:
        eng.x("UPDATE accounts SET role_id = ?, status = 'active', password_hash = ?, must_change_password = ?, "
              "failed_logins = 0, locked_until = NULL WHERE id = ?",
              (eng.role_id("Admin"), security.hash_password(a.password), force, row["id"]))
        print(f"Admin @{username} updated (force password change: {bool(force)}).")
    else:
        eng.create_account(username, username, "Admin", a.password, must_change=bool(force))
        print(f"Admin @{username} created (force password change: {bool(force)}).")
    eng.audit("admin defined via database tool", f"@{username}")


if __name__ == "__main__":
    main()
