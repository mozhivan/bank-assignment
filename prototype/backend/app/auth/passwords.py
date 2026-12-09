"""Password checks with argon2 (FR-001). Only salted hashes are stored; the seed job hashes the
demo password (seed/generators.py)."""

from __future__ import annotations

from functools import cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()


@cache
def _decoy_hash() -> str:
    return _hasher.hash("no such user")


def password_matches(password_hash: str | None, password: str) -> bool:
    """True when `password` matches the hash. With no hash (unknown username), a decoy hash is
    checked anyway, so the answer takes as long and gives nothing away (AS-1.1b)."""
    try:
        return _hasher.verify(password_hash or _decoy_hash(), password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False
