# Reference Document generation (FR-070 to FR-075)

`content/RD-01.yaml` to `RD-12.yaml` hold the metadata (FR-073) and the sections of the twelve
synthetic Reference Documents of spec §7.2. Every fact in them is invented for the demo; they are
not CBD policies or offers. The scripted Q&A answers in
`prototype/backend/app/llm/scripts/qa/` quote these files word for word, and a test checks it.

Each section becomes one passage at ingestion, so a fact a question needs must sit in the
section its script cites. RD-12's Q6 holds the planted instruction-override line (FR-074), which
ingestion quarantines.

## Generating

`make docs` (or `pnpm run docs`) runs `python -m docgen.generate` in the backend image, with this
folder mounted, and writes the twelve files to `output/`, which is committed (FR-075):

- `render_pdf.py`: RD-01 to RD-05, reportlab with `invariant=1`;
- `render_docx.py`: RD-06 to RD-09, python-docx with fixed core properties and zip entry times;
- `render_md.py` and `templates/document.md.j2`: RD-10 to RD-12.

Every section is laid out as its paragraphs, then its table, then its bullets. Every file has the
FR-072 notice at the top (and in each PDF and DOCX page header) and a metadata header block: a
key/value table in PDF and DOCX, YAML front matter in Markdown. The same content gives
byte-identical files, so `tests/unit/test_docgen.py` fails when `output/` is stale.
