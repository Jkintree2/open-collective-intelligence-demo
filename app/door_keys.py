"""The key a phone app holds to use the door (v0.4): making one, hashing it, reading it from a header. No I/O.

A key is shown to its member once. Only its SHA-256 hash is kept, so a copy of the database opens nothing.
"""
import hashlib
import secrets

PREFIX = "oci_"


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def new_key() -> tuple[str, str]:
    """A new key and the hash to keep for it."""
    key = PREFIX + secrets.token_urlsafe(32)
    return key, key_hash(key)


def bearer(header: str | None) -> str | None:
    """The key in an Authorization header, or None when the header is not "Bearer <one key>"."""
    parts = (header or "").split()
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].startswith(PREFIX):
        return None
    return parts[1]
