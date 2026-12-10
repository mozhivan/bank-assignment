#!/usr/bin/env python3
"""Task runner for the SME RM Assistant prototype.

All command logic lives here (plan §9.2). Two thin wrappers call this file and
add nothing: the root ``Makefile`` (``make <command>``, used from WSL, Linux and
CI) and ``scripts/dev.mjs`` behind the root ``package.json``
(``pnpm run <command>``). The direct form is ``python scripts/dev.py <command>``.

Standard library only, so it runs on a bare Python 3.10+ on Windows, WSL or Linux.
"""

from __future__ import annotations

import hashlib
import http.cookiejar
import json
import math
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
COMPOSE_FILE = ROOT / "docker-compose.yml"
COVERAGE_MATRIX = ROOT / "prototype" / "backend" / "tests" / "coverage_matrix.py"
ALL_PROFILES = ("app", "seed", "ingest", "test", "eval", "api-types", "presentation")

def setting(name: str, default: str) -> str:
    """A setting from the environment, else from .env, else its default (as Compose reads it)."""
    if name in os.environ:
        return os.environ[name]
    env = ROOT / ".env"
    for line in env.read_text(encoding="utf-8").splitlines() if env.exists() else []:
        key, _, value = line.partition("=")
        if key.strip() == name and not line.lstrip().startswith("#"):
            return value.strip()
    return default


PRESENTATION_URL = f"http://localhost:{setting('PRESENTATION_HOST_PORT', '8090')}"

URLS = (
    ("RM Assistant", "http://localhost:8080"),
    ("API docs", "http://localhost:8000/api/docs"),
    ("Telemetry (Aspire Dashboard)", "http://localhost:18888"),
    ("Presentation", PRESENTATION_URL),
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


def cmd_presentation(args: list[str]) -> int:
    """Only the presentation: no build, no seeding, no app (ticket 49)."""
    code = compose("up", "-d", "--wait", "presentation", *args, profiles=("presentation",))
    if code == 0:
        print(f"\n  {'Presentation':<30} {PRESENTATION_URL}")
    return code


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


API_SCHEMA = ROOT / "prototype" / "frontend" / "src" / "lib" / "openapi.json"
API_TYPES = ROOT / "prototype" / "frontend" / "src" / "lib" / "api-types.ts"


def cmd_api_types(args: list[str]) -> int:
    """Regenerate the frontend's API types from the backend's OpenAPI schema (plan §7)."""
    # Build first, on its own: `run --build` would print the build's progress into the schema.
    if code := compose("build", "backend", "api-types", profiles=("app", "api-types")):
        return code
    cmd = compose_cmd("run", "--rm", "--no-deps", "-T", "backend", "python", "-m", "app.openapi_dump",
                      profiles=("app",))
    info("$ " + " ".join(cmd).replace(str(COMPOSE_FILE), "docker-compose.yml"))
    if DRY_RUN:
        return 0
    dumped = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False)
    if dumped.returncode:
        print(dumped.stderr, file=sys.stderr)
        return fail("couldn't read the API schema from the backend image.", dumped.returncode)
    API_SCHEMA.write_text(dumped.stdout, encoding="utf-8", newline="\n")
    info(f"wrote {API_SCHEMA.relative_to(ROOT).as_posix()}")
    code = compose("run", "--rm", "-T", "api-types", profiles=("api-types",))
    if code:
        return code
    digest = hashlib.sha256(API_SCHEMA.read_bytes()).hexdigest()
    generated = API_TYPES.read_text(encoding="utf-8")
    API_TYPES.write_text(f"// From openapi.json, sha256 {digest}: `python scripts/dev.py api-types` regenerates it.\n"
                         + generated, encoding="utf-8", newline="\n")
    info(f"wrote {API_TYPES.relative_to(ROOT).as_posix()}")
    return 0


def cmd_eval(args: list[str]) -> int:
    return one_off("eval", "eval", args)


def cmd_logs(args: list[str]) -> int:
    return compose("logs", "-f", *args, profiles=ALL_PROFILES)


# --------------------------------------------------------------------------- timings (plan §12)
# NFR-003 and NFR-004: measured and reported, never tuned. Seconds.
TARGETS = {"cold_up": 900, "warm_up": 120, "digest": 2.0, "qa_first_token": 1.5, "drafts": 3.0}
APP = "http://localhost:8080"


@dataclass
class Measure:
    name: str
    samples: list[float]
    target: float | None  # None: reported for information only
    note: str = ""


def percentile(values: list[float], p: float) -> float:
    """Nearest rank: with 10 calls, p50 is the 5th fastest and p95 the slowest."""
    ordered = sorted(values)
    return ordered[max(1, math.ceil(p / 100 * len(ordered))) - 1]


def _secs(value: float) -> str:
    return f"{value:.2f} s" if value < 10 else f"{value:.1f} s"


def timings_report(measures: list[Measure]) -> list[str]:
    """One line each, against its target. A series is judged on its p95."""
    lines = []
    for m in measures:
        target = "no target" if m.target is None else f"target <= {m.target:g} s"
        if not m.samples:
            value, worst = m.note, None
        elif len(m.samples) == 1:
            value, worst = _secs(m.samples[0]), m.samples[0]
        else:
            worst = percentile(m.samples, 95)
            value = f"p50 {_secs(percentile(m.samples, 50))}   p95 {_secs(worst)}"
        verdict = "" if worst is None or m.target is None else ("ok" if worst <= m.target else "MISS")
        lines.append(f"  {m.name:<20} {value:<25} {target:<17} {verdict}".rstrip())
    return lines


class _Client:
    """A signed-in session against the running app, standard library only."""

    def __init__(self, username: str) -> None:
        self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.call("POST", "/api/auth/demo-login", {"username": username})

    def call(self, method: str, path: str, body: object = None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(APP + path, data=data, method=method, headers={"Content-Type": "application/json"})
        return self._opener.open(request, timeout=120)

    def json(self, method: str, path: str, body: object = None) -> dict:
        with self.call(method, path, body) as response:
            return json.loads(response.read() or b"null")


def _timed(action: Callable[[], object]) -> float:
    start = time.perf_counter()
    action()
    return time.perf_counter() - start


def _wait_until_ready(timeout: float = 1800) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{APP}/api/health", timeout=5) as response:
                if response.status == 200:
                    return True
        except OSError:
            pass
        time.sleep(1)
    return False


def _first_token(client: _Client, question_id: str) -> float:
    start = time.perf_counter()
    with client.call("POST", "/api/qa/ask", {"question_id": question_id}) as stream:
        for line in stream:
            if line.startswith(b"event: token"):
                return time.perf_counter() - start
    raise RuntimeError(f"{question_id}: the answer had no token")


def _measure_up(cold: bool) -> float | None:
    """Seconds from `up` to a healthy app. Cold: a separate Compose project with fresh volumes and
    images rebuilt without the build cache, removed afterwards; the usual stack's data is untouched."""
    compose("down", profiles=ALL_PROFILES)
    project = ("-p", "rm-assistant-timings") if cold else ()
    start = time.monotonic()
    if cold:
        code = run(compose_cmd(*project, "build", "--no-cache", "--pull", profiles=("app",)))
        code = code or run(compose_cmd(*project, "up", "-d", profiles=("app",)))
    else:
        code = run(compose_cmd("up", "-d", "--build", profiles=("app",)))
    ready = code == 0 and _wait_until_ready()
    elapsed = time.monotonic() - start
    if cold:
        run(compose_cmd(*project, "down", "-v", profiles=ALL_PROFILES))
    return elapsed if ready else None


def cmd_timings(args: list[str]) -> int:
    """`timings [--cold]`: start-up and latency against NFR-003 and NFR-004, over 10 calls each."""
    cold = "--cold" in args
    calls = 10
    if DRY_RUN:
        return 0
    measures = []
    if cold:
        info("cold up: rebuilding every image without the build cache, in a separate project (several minutes)")
        cold_up = _measure_up(cold=True)
        measures.append(Measure("Cold up", [cold_up] if cold_up else [], TARGETS["cold_up"], note="failed"))
    warm_up = _measure_up(cold=False)
    measures.append(Measure("Warm up", [warm_up] if warm_up else [], TARGETS["warm_up"], note="failed"))
    if warm_up is None:
        print("\n".join(timings_report(measures)))
        return fail("the app did not become healthy")

    # Today's Digest is a cache: cleared for one RM, the first call builds it again, which has no
    # target of its own (NFR-003 times the loads after it).
    clear = "DELETE FROM digest_cache WHERE rm_id = (SELECT id FROM users WHERE username = 'rm.aisha')"
    run(compose_cmd("exec", "-T", "postgres", "sh", "-c", f'psql -U "$POSTGRES_USER" -d assistant -qc "{clear}"',
                    profiles=("app",)))
    aisha = _Client("rm.aisha")
    first = _timed(lambda: aisha.json("GET", "/api/digest"))
    digest = [_timed(lambda: aisha.json("GET", "/api/digest")) for _ in range(calls)]
    questions = [f"PQ-{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14)]
    first_tokens = [_first_token(aisha, questions[i % len(questions)]) for i in range(calls)]

    # Follow-up as the second RM, each batch rejected at once: nothing reaches the CRM (FR-044).
    omar = _Client("rm.omar")
    customer = omar.json("GET", "/api/customers")[0]["id"]
    contact = omar.json("GET", f"/api/customers/{customer}")["contacts"][0]["id"]
    samples = omar.json("GET", "/api/followup/samples")["samples"]
    drafts = []
    for i in range(calls):
        body = {"customer_id": customer, "contact_ids": [contact], "notes": samples[i % len(samples)]["notes"]}
        start = time.perf_counter()
        batch = omar.json("POST", "/api/followup", body)
        drafts.append(time.perf_counter() - start)
        omar.json("POST", f"/api/drafts/{batch['batch_id']}/reject", {})

    measures += [
        Measure("Digest, first build", [first], None),
        Measure(f"Digest, {calls} calls", digest, TARGETS["digest"]),
        Measure("Q&A first token", first_tokens, TARGETS["qa_first_token"]),
        Measure("Follow-up Drafts", drafts, TARGETS["drafts"]),
    ]
    print("\nTimings (NFR-003, NFR-004): measured and reported, not tuned (plan, section 12)")
    print("\n".join(timings_report(measures)))
    if cold:
        print("  Cold up rebuilds every image; base images already on this machine are not downloaded again.")
    return 0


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
    Command("presentation", "Start only the presentation and print its link", cmd_presentation),
    Command("down", "Stop everything; data volumes are kept", cmd_down),
    Command("refresh", "Re-seed business data with dates from today; keeps knowledge base and history", cmd_refresh),
    Command("reset", "Wipe all four databases, then migrate, seed and ingest again", cmd_reset),
    Command("docs", "Regenerate the synthetic Reference Documents", cmd_docs),
    Command("ingest", "Ingest Reference Documents that changed", cmd_ingest),
    Command("test", "Run backend and frontend tests and print requirement coverage", cmd_test),
    Command("eval", "Run the retrieval and citation eval harness", cmd_eval),
    Command("api-types", "Regenerate the frontend's API types from the backend's OpenAPI schema", cmd_api_types),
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
