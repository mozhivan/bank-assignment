"""Requirement coverage matrix (FR-130, SC-005, plan §11).

Collects the requirement IDs named in test names, backend and frontend, compares them with the
IDs defined in `specs/spec.md`, and prints each one as covered, manual or missing.

A test covers an ID by naming it: `test_FR_024_not_found_below_threshold`,
`test_AS_1_1a_password_sign_in`, or a Vitest title such as `"FR-131: language switch"`.
Coverage means a test exists; whether it passes is what the test run itself reports.

Standard library only: `make test` runs it on the host after both suites.

    python prototype/backend/tests/coverage_matrix.py [--strict]

`--strict` exits 1 if anything is missing (for T-062 onwards).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# prototype/backend/tests/coverage_matrix.py → the repository root. In the backend image the file
# sits at /app/tests and the spec isn't there; only the parsing is unit-tested in that case.
_HERE = Path(__file__).resolve()
REPO = _HERE.parents[3] if len(_HERE.parents) > 3 else _HERE.parent
SPEC = REPO / "specs" / "spec.md"
BACKEND_TESTS = REPO / "prototype" / "backend" / "tests"
FRONTEND_SRC = REPO / "prototype" / "frontend" / "src"

# Checked by hand and listed as manual (FR-130). AS-4.1(c) is one part of AS-4.1, so it gets
# its own row; parts (a) and (b) still need an automated test.
MANUAL = {
    "AS-4.1c": "dictation in the browser (AS-4.1 part c): MT-37 in docs/testing/manual-test-cases.md",
    "AS-8.5": "offline demo (SC-007): MT-38 in docs/testing/manual-test-cases.md",
    "SC-007": "every demo flow with the network off (NFR-001): MT-38 in docs/testing/manual-test-cases.md",
}

KINDS = ("AS", "FR", "NFR", "SC")

# A definition is a list item that starts with the bold ID: "- **FR-024** ..." or "- **NFR-005 Name:** ...".
_DEFINITION = re.compile(r"^- \*\*((?:AS-\d+\.\d+[a-z]?)|(?:N?FR|SC)-\d{3})\b", re.MULTILINE)
# In test names: AS_3_6 / AS-3.6 / AS_1_1a, FR_024 / FR-024, NFR_005, SC_006.
_AS_IN_NAME = re.compile(r"(?<![A-Za-z])AS[_-](\d+)[_.](\d+)([a-z]?)(?![A-Za-z0-9])")
_NUM_IN_NAME = re.compile(r"(?<![A-Za-z])(NFR|FR|SC)[_-](\d{3})(?!\d)")
_PY_TEST = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)\s*\(", re.MULTILINE)
_TS_TEST = re.compile(r"\b(?:it|test|describe)(?:\.\w+)?\(\s*([\"'`])(.*?)\1", re.DOTALL)
# A table test: it.each([...])("AS-6.2: %s ...", ...). The title follows the table's closing ")(".
_TS_EACH = re.compile(r"\b(?:it|test|describe)\.each\(.*?\)\(\s*([\"'`])(.*?)\1", re.DOTALL)


@dataclass
class Row:
    id: str
    status: str  # covered | manual | missing
    tests: list[str] = field(default_factory=list)
    note: str = ""


def spec_ids(spec_text: str) -> list[str]:
    """IDs defined in the spec, in document order (mentions in running text are ignored)."""
    seen: dict[str, None] = {}
    for match in _DEFINITION.finditer(spec_text):
        seen.setdefault(match.group(1), None)
    return list(seen)


def ids_in_test_name(name: str) -> set[str]:
    found = {f"AS-{a}.{b}{c}" for a, b, c in _AS_IN_NAME.findall(name)}
    found |= {f"{kind}-{num}" for kind, num in _NUM_IN_NAME.findall(name)}
    return found


def names_in_test_source(source: str, filename: str) -> list[str]:
    """Test function names in a Python file, or it/test/describe titles in a TypeScript file."""
    if filename.endswith(".py"):
        return _PY_TEST.findall(source)
    found = [(m.start(), m.group(2)) for pattern in (_TS_TEST, _TS_EACH) for m in pattern.finditer(source)]
    return [title for _, title in sorted(found)]


def collect_test_names(backend: Path = BACKEND_TESTS, frontend: Path = FRONTEND_SRC) -> dict[str, str]:
    """Every test name in the repository, mapped to the file it's in."""
    names: dict[str, str] = {}
    files = sorted(backend.rglob("test_*.py")) if backend.exists() else []
    for pattern in ("*.test.ts", "*.test.tsx"):
        files += sorted(frontend.rglob(pattern)) if frontend.exists() else []
    for path in files:
        if "node_modules" in path.parts:
            continue
        for name in names_in_test_source(path.read_text(encoding="utf-8"), path.name):
            names.setdefault(name, path.relative_to(REPO).as_posix() if path.is_relative_to(REPO) else str(path))
    return names


def build_matrix(ids: list[str], test_names: dict[str, str], manual: dict[str, str] = MANUAL) -> list[Row]:
    covering: dict[str, list[str]] = {}
    for name in test_names:
        for requirement in ids_in_test_name(name):
            covering.setdefault(requirement, []).append(name)

    rows: list[Row] = []
    for requirement in ids:
        if requirement in manual:
            rows.append(Row(requirement, "manual", covering.get(requirement, []), manual[requirement]))
        else:
            tests = covering.get(requirement, [])
            rows.append(Row(requirement, "covered" if tests else "missing", tests))
        for part, note in manual.items():  # e.g. AS-4.1c right after AS-4.1
            if part != requirement and part.startswith(requirement) and part[len(requirement) :].isalpha():
                rows.append(Row(part, "manual", covering.get(part, []), note))
    return rows


def render(rows: list[Row]) -> str:
    lines = ["", "Requirement coverage (spec.md IDs named by tests; FR-130, SC-005)", ""]
    for kind in KINDS:
        group = [r for r in rows if r.id.split("-")[0] == kind]
        if not group:
            continue
        counts = {s: sum(r.status == s for r in group) for s in ("covered", "manual", "missing")}
        lines.append(
            f"{kind}: {counts['covered']} covered, {counts['manual']} manual, {counts['missing']} missing"
            f" (of {len(group)})"
        )
        for row in group:
            detail = ", ".join(row.tests[:3]) + (" …" if len(row.tests) > 3 else "") if row.tests else row.note
            lines.append(f"  {row.id:<9} {row.status:<8} {detail}".rstrip())
        lines.append("")
    total = {s: sum(r.status == s for r in rows) for s in ("covered", "manual", "missing")}
    lines.append(f"Total: {total['covered']} covered, {total['manual']} manual, {total['missing']} missing")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--strict", action="store_true", help="exit 1 if any requirement is missing")
    args = parser.parse_args(argv)
    rows = build_matrix(spec_ids(SPEC.read_text(encoding="utf-8")), collect_test_names())
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    print(render(rows))
    return 1 if args.strict and any(r.status == "missing" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
