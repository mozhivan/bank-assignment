"""SC-001: the README is what gets someone from a fresh copy to a working demo, so it must match the
wrapper, the settings and the seed. Read from the repository, mounted at REPO_ROOT in the test
container."""

from __future__ import annotations

import os
import re
from pathlib import Path

from seed.identities import IDENTITIES

REPO = Path(os.environ["REPO_ROOT"]) if "REPO_ROOT" in os.environ else Path(__file__).resolve().parents[4]


def readme() -> str:
    return (REPO / "README.md").read_text(encoding="utf-8")


def test_SC_001_the_readme_gives_the_one_command_start_in_all_three_forms():
    text = readme()
    for start in ("make up", "pnpm run up", "python scripts/dev.py up"):
        assert start in text


def test_SC_001_the_readme_lists_every_wrapper_command_and_url():
    dev = (REPO / "scripts" / "dev.py").read_text(encoding="utf-8")
    commands = re.findall(r'Command\("([a-z]+)"', dev)
    urls = re.findall(r'\("[^"]+", "(http://localhost:\d+[^"]*)"\)', dev)
    listed = set(re.findall(r"^\| `([a-z]+)` \|", readme(), re.MULTILINE))
    assert set(commands) == listed
    assert len(urls) == 3 and all(url in readme() for url in urls)


def test_SC_001_the_readme_signs_in_with_the_seeded_people_and_the_default_password():
    [password] = re.findall(r"^DEMO_PASSWORD=(.+)$", (REPO / ".env.example").read_text(encoding="utf-8"), re.MULTILINE)
    text = readme()
    assert f"`{password}`" in text and "DEMO_QUICK_SIGNIN=false" in text
    for identity in IDENTITIES.values():
        assert f"`{identity.username}`" in text and identity.display_name in text


def test_the_readme_gives_both_ways_to_see_the_presentation():
    text = readme()
    assert "## See the presentation" in text
    assert "http://localhost:8090" in text and "make presentation" in text
    assert "From disk" in text and "presentation/index.html" in text
