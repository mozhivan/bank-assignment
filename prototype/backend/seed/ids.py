"""Fixed IDs (plan §5.12): every seeded row's UUID is a UUIDv5 of a stable business key, such as
`customer:C-RM1-07`. The same key gives the same ID on every run, so refresh keeps Drafts,
traces and audit events pointing at the right records (FR-105)."""

from __future__ import annotations

import uuid

# Arbitrary but fixed: changing it would change every seeded ID.
NAMESPACE = uuid.UUID("6f1c3a52-6a1e-5c0e-9b7d-2c1b5e0a7d41")


def uuid_for(kind: str, key: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"{kind}:{key}")
