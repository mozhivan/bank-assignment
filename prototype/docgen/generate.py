"""`make docs`: renders every `content/RD-xx.yaml` into `output/` (FR-070, FR-075). The same
content gives byte-identical files, so a rerun with no content change leaves git clean."""

from __future__ import annotations

import sys
from pathlib import Path

from docgen import render_docx, render_md, render_pdf
from docgen.model import CONTENT_DIR, OUTPUT_DIR, load_all

RENDERERS = {"pdf": render_pdf.render, "docx": render_docx.render, "md": render_md.render}


def generate(output_dir: Path = OUTPUT_DIR, content_dir: Path = CONTENT_DIR) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    documents = load_all(content_dir)
    wanted = {d.filename for d in documents}
    for stale in output_dir.glob("RD-*"):  # a renamed title or version leaves no orphan behind
        if stale.name not in wanted:
            stale.unlink()
    paths = []
    for doc in documents:
        path = output_dir / doc.filename
        RENDERERS[doc.format](doc, path)
        paths.append(path)
    return paths


def main() -> int:
    paths = generate()
    for path in paths:
        print(f"[docs] {path.name}")
    print(f"[docs] {len(paths)} Reference Documents written to {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
