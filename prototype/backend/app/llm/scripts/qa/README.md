# Scripted Q&A answers (plan §5.4, spec §8)

One file per predefined question. `answers.rm` is the answer for an RM; `answers.team_lead`, when
present, replaces it for a Team Lead (only PQ-09 differs). Each sentence has the text the mock
model streams and a citation: `doc_id`, `section` (the heading in `prototype/docgen/content`) and
`quote`, which must appear word for word in that section. `tests/unit/test_qa_script_quotes.py`
checks this. `outcome: not_found` (PQ-12) and `outcome: blocked` (PQ-13) have no answer: the
guardrails answer for them. The catalogue (topics, Arabic labels, follow-ups) arrives in T-042.
