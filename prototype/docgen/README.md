# Reference Document generation (FR-070 to FR-075)

`content/RD-01.yaml` to `RD-12.yaml` hold the metadata (FR-073) and the sections of the twelve
synthetic Reference Documents of spec §7.2. Every fact in them is invented for the demo; they are
not CBD policies or offers. The scripted Q&A answers in
`prototype/backend/app/llm/scripts/qa/` quote these files word for word, and a test checks it.

Each section becomes one passage at ingestion, so a fact a question needs must sit in the
section its script cites. RD-12's Q6 holds the planted instruction-override line (FR-074), which
ingestion quarantines.
