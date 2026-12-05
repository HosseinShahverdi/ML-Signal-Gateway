"""Security helpers (brief section 10).

- Argon2id password hashes
- SHA-256 lookup hashes for access / login codes
- AES-256-GCM field encryption for *_enc columns, data keys wrapped by a master key
- Master key from Windows DPAPI when available (falls back to a local key file for dev)
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import sys
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_ph = PasswordHasher()  # argon2id defaults

# Unambiguous alphabet (no 0/O, 1/I/L)
CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


# -- passwords ----------------------------------------------------------------
def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(stored: str, password: str) -> bool:
    try:
        return _ph.verify(stored, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


# -- codes ----------------------------------------------------------------------
def new_access_code() -> str:
    """Format XXX-XXX-XXX, e.g. 7KQ-4M9-X2P."""
    raw = "".join(secrets.choice(CODE_ALPHABET) for _ in range(9))
    return f"{raw[0:3]}-{raw[3:6]}-{raw[6:9]}"


def new_login_code() -> str:
    """Six digits, shown as 482 - 913, valid 10 minutes."""
    n = f"{secrets.randbelow(10**6):06d}"
    return f"{n[:3]}-{n[3:]}"


def normalize_code(code: str) -> str:
    return "".join(ch for ch in code.upper() if ch.isalnum())


def code_lookup_hash(code: str, pepper: bytes = b"") -> str:
    return hashlib.sha256(pepper + normalize_code(code).encode()).hexdigest()


def constant_eq(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())


# -- field encryption ---------------------------------------------------------
class FieldCipher:
    """AES-256-GCM. Output: base64(version|nonce|ciphertext+tag). AAD binds table.column."""

    VERSION = b"\x01"

    def __init__(self, key: bytes):
        if len(key) != 32:
            raise ValueError("AES-256 key must be 32 bytes")
        self._aead = AESGCM(key)

    @staticmethod
    def generate_key() -> bytes:
        return AESGCM.generate_key(bit_length=256)

    def encrypt(self, plaintext: str | bytes, aad: str = "") -> str:
        data = plaintext.encode() if isinstance(plaintext, str) else plaintext
        nonce = os.urandom(12)
        ct = self._aead.encrypt(nonce, data, aad.encode() or None)
        return base64.b64encode(self.VERSION + nonce + ct).decode()

    def decrypt(self, token: str, aad: str = "") -> bytes:
        raw = base64.b64decode(token)
        if raw[:1] != self.VERSION:
            raise ValueError("unknown cipher version")
        return self._aead.decrypt(raw[1:13], raw[13:], aad.encode() or None)


def wrap_key(master: bytes, data_key: bytes) -> str:
    return FieldCipher(master).encrypt(data_key, aad="encryption_keys")


def unwrap_key(master: bytes, wrapped: str) -> bytes:
    return FieldCipher(master).decrypt(wrapped, aad="encryption_keys")


# -- master key (DPAPI on Windows) ---------------------------------------------
def _dpapi(data: bytes, protect: bool) -> bytes:  # pragma: no cover - Windows only
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    blob_in = BLOB(len(data), buf)
    blob_out = BLOB()
    crypt32 = ctypes.windll.crypt32
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    ok = fn(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out))
    if not ok:
        raise OSError("DPAPI call failed")
    out = ctypes.string_at(blob_out.pbData, blob_out.cbData)
    ctypes.windll.kernel32.LocalFree(blob_out.pbData)
    return out


def load_or_create_master_key(path: Path) -> tuple[bytes, str]:
    """Returns (key, protection). The key file is DPAPI-protected on Windows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    win = sys.platform == "win32"
    if path.exists():
        blob = path.read_bytes()
        return (_dpapi(blob, False) if win else blob), ("dpapi" if win else "file (dev only)")
    key = FieldCipher.generate_key()
    path.write_bytes(_dpapi(key, True) if win else key)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key, ("dpapi" if win else "file (dev only)")


def mask(value: str, keep: int = 4) -> str:
    if len(value) <= keep:
        return "*" * len(value)
    return value[:keep] + "***"
