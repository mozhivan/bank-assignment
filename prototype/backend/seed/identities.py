"""The three seeded identities (spec §3: 2 RMs in one team, 1 Team Lead). All fictitious.

The seed job (T-010) creates them, and the test fixtures sign in as them by these keys.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Identity:
    key: str
    username: str
    display_name: str
    role: str  # "rm" | "team_lead"


RM_A = Identity("rm_a", "rm.aisha", "Aisha Al Mansoori", "rm")
RM_B = Identity("rm_b", "rm.omar", "Omar Haddad", "rm")
TEAM_LEAD = Identity("team_lead", "tl.layla", "Layla Rahman", "team_lead")

IDENTITIES: dict[str, Identity] = {i.key: i for i in (RM_A, RM_B, TEAM_LEAD)}
