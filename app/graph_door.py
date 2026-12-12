"""The door's Cypher (03_schema.md, v0.4, Q62 to Q66): the key a member's phone app holds.

Only the key's SHA-256 hash is kept (door_keys.key_hash), on the member's own Person. None of these
statements returns `admin`: a key never carries administrator rights.
"""
from typing import Any

from app.graph_runtime import _read, _write

# Q62. The member a key belongs to, on every call through the door. As Q13: active and accepted only.
MEMBER_BY_KEY = """
MATCH (p:Person {door_key_hash: $key_hash})
WHERE p.active AND p.accepted_at IS NOT NULL
RETURN p.key AS key, p.name AS name, p.email AS email, coalesce(p.door_write, false) AS write
"""

# Q63. Make a key, or replace the one before it. A new key can only read.
SET_KEY = """
MATCH (p:Person {key: $key})
WHERE p.email IS NOT NULL AND p.active AND p.accepted_at IS NOT NULL
SET p.door_key_hash = $key_hash, p.door_key_made_at = $now, p.door_write = false
"""

# Q64. Withdraw the key.
WITHDRAW_KEY = """
MATCH (p:Person {key: $key})
REMOVE p.door_key_hash, p.door_key_made_at, p.door_write
"""

# Q65. Let the key post, or stop it. Nothing changes without a key.
SET_WRITE = """
MATCH (p:Person {key: $key})
WHERE p.door_key_hash IS NOT NULL
SET p.door_write = $on
RETURN count(p) AS changed
"""

# Q66. What My account shows about the key. Never the hash.
KEY_STATE = """
MATCH (p:Person {key: $key})
WHERE p.door_key_hash IS NOT NULL
RETURN p.door_key_made_at AS made_at, coalesce(p.door_write, false) AS write
"""


def member_by_key(key_hash: str) -> dict[str, Any] | None:
    rows = _read(MEMBER_BY_KEY, key_hash=key_hash)
    return rows[0] if rows else None


def set_key(person_key: str, key_hash: str, now) -> None:
    _write(SET_KEY, key=person_key, key_hash=key_hash, now=now)


def withdraw_key(person_key: str) -> None:
    _write(WITHDRAW_KEY, key=person_key)


def set_write(person_key: str, on: bool) -> bool:
    rows = _write(SET_WRITE, key=person_key, on=bool(on))
    return bool(rows and rows[0]["changed"])


def key_state(person_key: str) -> dict[str, Any] | None:
    rows = _read(KEY_STATE, key=person_key)
    return rows[0] if rows else None
