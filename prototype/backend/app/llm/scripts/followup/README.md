# Sample Meeting Notes and their scripted Drafts (spec §9, plan §5.5)

One file per sample. `notes` is what the RM submits (the UI offers it from `GET /api/followup/samples`),
and `notes_sha256` is the SHA-256 of those notes normalised (lower case, whitespace collapsed).
When submitted notes have that hash, the mock model returns `extraction`, a `FollowUpExtraction`;
any other notes go to the heuristic extractor (`app/llm/heuristics.py`). `{contact_name}` and
`{rm_name}` in the email are filled from the request. After editing `notes`, recompute the hash:
`tests/unit/test_followup_heuristics.py` fails until it matches.

Due dates stay as written (`due_text`); the Follow-up resolves them against the meeting date.
All names, numbers and IDs are invented.
