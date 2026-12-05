"""Database access: installs db/install.sql, loads named queries Q01-Q20.

SQLCipher is used when `sqlcipher3` is installed (production, key from DPAPI);
plain sqlite3 is used for development and tests.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

INSTALL_SQL = Path(__file__).resolve().parents[2] / "db" / "install.sql"
_Q = re.compile(r"^-- (Q\d\d) (\w+): (.+)$", re.M)


def connect(path: str | Path = ":memory:", key: str | None = None):
    if key:
        try:
            from sqlcipher3 import dbapi2 as sqlcipher  # type: ignore
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("Install sqlcipher3 to open an encrypted database") from e
        con = sqlcipher.connect(str(path))
        # PRAGMA cannot take bound parameters; the key comes from DPAPI, never from user input.
        safe = key.replace("'", "''")
        con.execute(f"PRAGMA key = '{safe}'")
    else:
        con = sqlite3.connect(str(path))
        con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def install(con) -> None:
    con.executescript(INSTALL_SQL.read_text(encoding="utf-8"))
    con.commit()


def named_queries() -> dict[str, tuple[str, str]]:
    """{'Q01': ('signal_feed', 'SELECT ...'), ...}"""
    return {m.group(1): (m.group(2), m.group(3).strip()) for m in _Q.finditer(INSTALL_SQL.read_text(encoding="utf-8"))}


def q(con, qid: str, **params):
    _, sql = named_queries()[qid]
    return con.execute(sql, params)
