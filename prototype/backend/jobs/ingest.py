"""`make ingest`: ingest new and changed Reference Documents (FR-080 to FR-084).
`--if-empty` (used by bootstrap) does nothing when the knowledge base already has documents."""

from __future__ import annotations

import argparse
import asyncio
import sys

from app.config import get_settings
from ingestion.runs import ingest
from jobs.migrate import describe, migrate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ingest", description=__doc__)
    parser.add_argument("--if-empty", action="store_true", help="skip when documents already exist (FR-084)")
    args = parser.parse_args(argv)
    # Self-sufficient: a database that is behind is brought up to date first.
    applied = migrate()
    if any(applied.values()):
        print("\n".join(describe(applied, get_settings().database_suffix)), flush=True)
    report = asyncio.run(ingest(get_settings(), if_empty=args.if_empty))
    print(f"[ingest] {report.summary()}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
