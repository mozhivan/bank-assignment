# 10: T-021 Document renderers and generation

**Task:** T-021 · **Track:** track-b · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-021-document-renderers-and-generation)

**Delivers:** FR-070, FR-071, FR-072, FR-075, NFR-007, R-3

**Blocked by:** 09 (T-020)

**Status:** ready-for-agent

## What to build

- Jinja2 → Markdown (RD-10 to RD-12), `reportlab` → PDF (RD-01 to RD-05, `invariant=1`), and `python-docx` → DOCX (RD-06 to RD-09, fixed properties).
- The synthetic notice on every page or at the top, and a metadata header block in every file.
- `make docs`. Commit `docgen/output/`.

## Acceptance criteria

- [ ] Running generation twice produces identical files, or identical text if R-3's fallback applies, and every file opens in its native viewer showing the notice.
