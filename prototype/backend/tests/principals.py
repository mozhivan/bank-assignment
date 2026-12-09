"""Who is asking, from the seeded data set: an identity's RM ID, its Portfolio as the data set
defines it (the independent truth the access tests compare with), and its resolved Principal."""

from __future__ import annotations

import uuid

from app.auth.principal import Principal, resolve_principal
from app.auth.sessions import SignedInUser
from seed.identities import Identity
from seed.ids import uuid_for


def rm_id(identity: Identity) -> uuid.UUID:
    return uuid_for("user", identity.username)


def portfolio(dataset, identity: Identity) -> set[str]:
    return {str(c["id"]) for c in dataset.crm["customers"] if c["rm_id"] == rm_id(identity)}


async def principal_of(app, dataset, identity: Identity) -> Principal:
    [user] = [u for u in dataset.assistant["users"] if u["username"] == identity.username]
    signed_in = SignedInUser(user["id"], user["username"], user["display_name"], user["role"], user["team_id"], "-")
    return await resolve_principal(app.state.databases, signed_in)
