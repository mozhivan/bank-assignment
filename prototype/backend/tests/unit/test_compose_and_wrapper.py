"""FR-140 and FR-141: the Compose profiles and the one-command wrapper. tests-backend mounts
these repo-root files read-only at $REPO_ROOT (docker-compose.yml)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(os.environ.get("REPO_ROOT", "/repo"))
pytestmark = pytest.mark.skipif(
    not (REPO / "docker-compose.yml").exists(), reason="repo files not mounted (see tests-backend in docker-compose.yml)"
)

# FR-141: one wrapper command each for these.
REQUIRED_COMMANDS = {"up", "down", "reset", "refresh", "docs", "ingest", "test", "eval", "logs"}


@pytest.fixture(scope="module")
def services() -> dict[str, dict]:
    return yaml.safe_load((REPO / "docker-compose.yml").read_text(encoding="utf-8"))["services"]


def in_profile(services: dict[str, dict], profile: str) -> set[str]:
    return {name for name, service in services.items() if profile in service.get("profiles", [])}


def test_FR_140_compose_profiles_hold_their_services(services):
    assert {"frontend", "backend", "postgres", "aspire-dashboard", "bootstrap"} <= in_profile(services, "app")
    assert {"docs", "refresh", "reset", "postgres"} <= in_profile(services, "seed")
    assert {"ingest", "postgres"} <= in_profile(services, "ingest")
    assert {"tests-backend", "tests-frontend", "postgres"} <= in_profile(services, "test")
    assert {"eval", "postgres"} <= in_profile(services, "eval")


def test_FR_132_the_eval_job_takes_its_options_from_the_wrapper(services):
    # An entrypoint, not a command: `make eval -- --min-similarity 0.45` appends to it.
    assert services["eval"]["entrypoint"] == ["python", "-m", "eval.run_eval"]
    assert "command" not in services["eval"]
    # The eval set is read from the repo, and report.json is written back to it (plan §11).
    assert "./prototype/backend/eval:/app/eval" in services["eval"]["volumes"]


def dry_run(command: str) -> list[str]:
    """The commands the wrapper would run, without Docker."""
    result = subprocess.run([sys.executable, str(REPO / "scripts" / "dev.py"), "--dry-run", command],
                            capture_output=True, text=True, check=True)
    return [line.removeprefix("[dev] $ ") for line in result.stdout.splitlines() if line.startswith("[dev] $ ")]


def test_AS_8_3_the_test_command_runs_both_suites_in_containers_then_reports_by_requirement(services):
    assert [services[s]["build"]["target"] for s in ("tests-backend", "tests-frontend")] == ["test", "test"]
    build, backend, frontend, matrix = dry_run("test")
    assert build.endswith("--profile test build tests-backend tests-frontend")
    assert backend.endswith("--profile test run --rm --build tests-backend")
    assert frontend.endswith("--profile test run --rm --build tests-frontend")
    assert matrix.endswith("coverage_matrix.py")


def test_AS_8_4_the_eval_command_runs_the_eval_job(services):
    assert dry_run("eval") == ["docker compose -f docker-compose.yml --profile eval run --rm --build eval"]


def test_FR_140_AS_8_1_the_backend_starts_only_after_bootstrap_succeeds(services):
    assert services["backend"]["depends_on"]["bootstrap"]["condition"] == "service_completed_successfully"
    assert services["bootstrap"]["command"] == ["python", "-m", "jobs.bootstrap"]


def test_FR_141_one_wrapper_command_each_in_dev_py_make_and_pnpm():
    dev = set(re.findall(r'Command\("([a-z]+)"', (REPO / "scripts" / "dev.py").read_text(encoding="utf-8")))
    [make] = re.findall(r"^COMMANDS := (.+)$", (REPO / "Makefile").read_text(encoding="utf-8"), re.MULTILINE)
    pnpm = json.loads((REPO / "package.json").read_text(encoding="utf-8"))["scripts"]
    assert REQUIRED_COMMANDS <= dev
    assert REQUIRED_COMMANDS <= set(make.split())
    assert REQUIRED_COMMANDS <= set(pnpm)
    assert all(pnpm[name] == f"node scripts/dev.mjs {name}" for name in REQUIRED_COMMANDS)


def test_every_wrapper_command_is_in_make_and_pnpm_too():
    dev = set(re.findall(r'Command\("([a-z-]+)"', (REPO / "scripts" / "dev.py").read_text(encoding="utf-8")))
    [make] = re.findall(r"^COMMANDS := (.+)$", (REPO / "Makefile").read_text(encoding="utf-8"), re.MULTILINE)
    pnpm = json.loads((REPO / "package.json").read_text(encoding="utf-8"))["scripts"]
    assert dev == set(make.split()) == set(pnpm)


def test_the_presentation_is_a_small_nginx_container_with_only_the_slides_and_their_links(services):
    service = services["presentation"]
    assert service["image"].startswith("nginx:") and service["image"].endswith("-alpine")
    assert "build" not in service
    assert {"app", "presentation"} <= set(service["profiles"])
    assert service["ports"] == ["${PRESENTATION_HOST_PORT:-8090}:80"]
    assert all(volume.endswith(":ro") for volume in service["volumes"])
    sources = {volume.split(":")[0] for volume in service["volumes"]}
    assert sources == {"./presentation/nginx.conf", "./presentation", "./specs", "./docs", "./logs", "./GLOSSARY.md"}


def test_up_prints_the_presentation_link_and_presentation_starts_it_alone():
    source = (REPO / "scripts" / "dev.py").read_text(encoding="utf-8")
    assert '("Presentation", PRESENTATION_URL)' in source
    assert dry_run("presentation") == [
        "docker compose -f docker-compose.yml --profile presentation up -d --wait presentation"
    ]
    assert "--profile presentation" in dry_run("down")[0]
