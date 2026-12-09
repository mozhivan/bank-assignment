#!/usr/bin/env python3
"""Task runner for the SME RM Assistant prototype.

All command logic lives here (plan §9.2). Two thin wrappers call this file and
add nothing: the root ``Makefile`` (``make <command>``, used from WSL, Linux and
CI) and ``scripts/dev.mjs`` behind the root ``package.json``
(``pnpm run <command>``). The direct form is ``python scripts/dev.py <command>``.

Standard library only, so it runs on a bare Python 3.10+ on Windows, WSL or Linux.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
COMPOSE_FILE = ROOT / "docker-compose.yml"
COVERAGE_MATRIX = ROOT / "prototype" / "backend" / "tests" / "coverage_matrix.py"
ALL_PROFILES = ("app", "seed", "ingest", "test", "eval")

URLS = (
    ("RM Assistant", "http://localhost:8080"),
    ("API docs", "http://localhost:8000/api/docs"),
    ("Telemetry (Aspire Dashboard)", "http://localhost:18888"),
)

DRY_RUN = False


# --------------------------------------------------------------------------- helpers

def info(msg: str) -> None:
    print(f"[dev] {msg}", flush=True)


def fail(msg: str, code: int = 1) -> int:
    print(f"[dev] error: {msg}", file=sys.stderr, flush=True)
    return code


def compose_cmd(*args: str, profiles: tuple[str, ...] = ()) -> list[str]:
    cmd = ["docker", "compose", "-f", str(COMPOSE_FILE)]
    for profile in profiles:
        cmd += ["--profile", profile]
    return cmd + list(args)


def run(cmd: list[str]) -> int:
    """Run a command with live output and return its exit code."""
    shown = " ".join(cmd).replace(str(COMPOSE_FILE), "docker-compose.yml")
    info(f"$ {shown}")
    if DRY_RUN:
        return 0
    try:
        return subprocess.call(cmd, cwd=ROOT)
    except FileNotFoundError:
        return fail(f"'{cmd[0]}' was not found on PATH. Install Docker Desktop and make sure it is running.", 127)
    except KeyboardInterrupt:
        return 130


def preflight() -> int:
    """Checks shared by every command that needs Docker Compose."""
    if not COMPOSE_FILE.exists():
        return fail("docker-compose.yml does not exist yet. It is added in task T-002.", 2)
    if not DRY_RUN and shutil.which("docker") is None:
        return fail("Docker is not on PATH. Install Docker Desktop and make sure it is running.", 127)
    return 0


def compose(*args: str, profiles: tuple[str, ...] = ()) -> int:
    return preflight() or run(compose_cmd(*args, profiles=profiles))


def one_off(service: str, profile: str, extra: list[str]) -> int:
    """Run a single job container and remove it afterwards. `--build` first, so the job
    always runs the current code (a cached build takes a second or two)."""
    return compose("run", "--rm", "--build", service, *extra, profiles=(profile,))


# --------------------------------------------------------------------------- commands

def cmd_up(args: list[str]) -> int:
    # Remove the last bootstrap container, so the log printed below is this run's only.
    compose("rm", "--force", "--stop", "bootstrap", profiles=("app",))
    code = compose("up", "-d", "--build", *args, profiles=("app",))
    if code:
        return code
    # The bootstrap job prints what it did: seeded or skipped, ingested or
    # skipped, and the stale-data warning (FR-102, FR-104).
    run(compose_cmd("logs", "--no-log-prefix", "bootstrap", profiles=("app",)))
    print()
    for name, url in URLS:
        print(f"  {name:<30} {url}")
    return 0


def cmd_down(args: list[str]) -> int:
    # Every profile, so one-off jobs left running are stopped too. Volumes are kept.
    return compose("down", *args, profiles=ALL_PROFILES)


def cmd_refresh(args: list[str]) -> int:
    return one_off("refresh", "seed", args)


def cmd_reset(args: list[str]) -> int:
    # A database in use can't be dropped, so the backend stops for the reset and starts again
    # afterwards if it was running.
    running = subprocess.run(
        compose_cmd("ps", "--status", "running", "--quiet", "backend", profiles=("app",)),
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if running:
        compose("stop", "backend", profiles=("app",))
    code = one_off("reset", "seed", args)
    if running:
        compose("start", "backend", profiles=("app",))
    return code


def cmd_docs(args: list[str]) -> int:
    return one_off("docs", "seed", args)


def cmd_ingest(args: list[str]) -> int:
    return one_off("ingest", "ingest", args)


def cmd_test(args: list[str]) -> int:
    # Build first, so a code change is always what gets tested.
    code = compose("build", "tests-backend", "tests-frontend", profiles=("test",))
    if code:
        return code
    backend = one_off("tests-backend", "test", args)
    frontend = one_off("tests-frontend", "test", [])
    # Which spec IDs the tests name (FR-130, SC-005). Standard library only, so it runs here.
    run([sys.executable, str(COVERAGE_MATRIX)])
    return backend or frontend


def cmd_eval(args: list[str]) -> int:
    return one_off("eval", "eval", args)


def cmd_logs(args: list[str]) -> int:
    return compose("logs", "-f", *args, profiles=ALL_PROFILES)


def cmd_timings(args: list[str]) -> int:
    return fail("timings is not implemented yet. It arrives in task T-063.", 2)


def cmd_help(args: list[str]) -> int:
    print("SME RM Assistant prototype: commands\n")
    print("  make <command>             from WSL, Linux or CI (extra arguments: ARGS=...)")
    print("  pnpm run <command>         from any shell (extra arguments after the command)")
    print("  python scripts/dev.py <command> [--dry-run]\n")
    width = max(len(c.name) for c in COMMANDS)
    for c in COMMANDS:
        print(f"  {c.name:<{width}}  {c.summary}")
    print()
    return 0


@dataclass(frozen=True)
class Command:
    name: str
    summary: str
    handler: Callable[[list[str]], int]


COMMANDS: tuple[Command, ...] = (
    Command("up", "Build and start the app; bootstrap seeds and ingests once, then prints URLs", cmd_up),
    Command("down", "Stop everything; data volumes are kept", cmd_down),
    Command("refresh", "Re-seed business data with dates from today; keeps knowledge base and history", cmd_refresh),
    Command("reset", "Wipe all four databases, then migrate, seed and ingest again", cmd_reset),
    Command("docs", "Regenerate the synthetic Reference Documents", cmd_docs),
    Command("ingest", "Ingest Reference Documents that changed", cmd_ingest),
    Command("test", "Run backend and frontend tests and print requirement coverage", cmd_test),
    Command("eval", "Run the retrieval and citation eval harness", cmd_eval),
    Command("logs", "Follow logs, optionally for one service (e.g. logs backend)", cmd_logs),
    Command("timings", "Measure start-up and latency against NFR-003/004 (report only)", cmd_timings),
    Command("help", "List these commands", cmd_help),
)


def main(argv: list[str]) -> int:
    global DRY_RUN
    if "--dry-run" in argv:
        argv = [a for a in argv if a != "--dry-run"]
        DRY_RUN = True
    DRY_RUN = DRY_RUN or os.environ.get("DEV_DRY_RUN") == "1"

    name, args = (argv[0], argv[1:]) if argv else ("help", [])
    by_name = {c.name: c for c in COMMANDS}
    if name not in by_name:
        fail(f"unknown command '{name}'.")
        cmd_help([])
        return 2
    return by_name[name].handler(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
