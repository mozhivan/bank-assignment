# Scripted Q&A answers (plan §5.4, spec §8)

One file per predefined question. `answers.rm` is the answer for an RM; `answers.team_lead`, when
present, replaces it for a Team Lead (only PQ-09 differs). Each sentence has the text the mock
model streams and a citation: `doc_id`, `section` (the heading in `prototype/docgen/content`) and
`quote`, which must appear word for word in that section. `tests/unit/test_reference_content.py`
checks this, and `tests/acceptance/test_retrieval.py` checks every cited section is retrieved for
its question. `outcome: not_found` (PQ-12) and `outcome: blocked` (PQ-13) have no answer: the
guardrails answer for them. `catalogue.yaml` groups the questions by topic and holds their Arabic
labels, follow-ups and the policy owner a "not found" answer names.
