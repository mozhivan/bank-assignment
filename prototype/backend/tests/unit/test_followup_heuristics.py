"""The pure parts of Follow-up extraction (T-043, plan §11): date resolution against the meeting
date (FR-034, AS-4.3), sample matching by hash (FR-032), the sentence classifier and email
template (FR-033, FR-035), product linking (FR-033) and transcript conversion (FR-031).
Expected dates are worked by hand from a calendar; the meeting is on Wednesday 9 December 2026."""

from __future__ import annotations

from datetime import date

import pytest

from app.followup.products import link_product
from app.followup.samples import load_samples, match_sample, notes_sha256
from app.followup.transcripts import vtt_to_text
from app.llm.heuristics import extract, find_due_text, resolve_due_date
from app.schemas.llm import FollowUpExtraction

MEETING = date(2026, 12, 9)  # a Wednesday


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("by Thursday", date(2026, 12, 10)),
        ("Thursday", date(2026, 12, 10)),
        ("next Tuesday", date(2026, 12, 15)),
        ("by the 15th", date(2026, 12, 15)),
        ("by 15 Jan", date(2027, 1, 15)),
        ("before January 15", date(2027, 1, 15)),
        ("next week", date(2026, 12, 16)),
        ("tomorrow", date(2026, 12, 10)),
        ("by the end of this week", date(2026, 12, 11)),  # Friday: the UAE week ends on Friday
        ("end of next week", date(2026, 12, 18)),
        ("by the end of the month", date(2026, 12, 31)),
        ("by the 18th", date(2026, 12, 18)),
        ("within 2 weeks", date(2026, 12, 23)),
    ],
)
def test_FR_034_AS_4_3_relative_dates_resolve_against_the_meeting_date(text, expected):
    assert resolve_due_date(text, MEETING) == expected


def test_FR_034_a_due_date_on_a_weekend_moves_to_the_monday():
    assert resolve_due_date("in 3 days", MEETING) == date(2026, 12, 14)  # Saturday 12th → Monday 14th
    assert resolve_due_date("next month", MEETING) == date(2027, 1, 11)  # Saturday 9 Jan → Monday 11 Jan


def test_FR_034_text_without_a_date_resolves_to_nothing():
    assert resolve_due_date("as soon as possible", MEETING) is None
    assert resolve_due_date("", MEETING) is None


def test_FR_034_the_date_phrase_is_found_inside_a_sentence():
    assert find_due_text("I'll send the LC product sheet by Thursday.") == "by Thursday"
    assert find_due_text("He promised the management accounts by the 15th") == "by the 15th"
    assert find_due_text("Call back before 15 Jan to confirm") == "before 15 Jan"
    assert find_due_text("They may expand next year") is None  # "may" is not a month here


def test_FR_032_every_sample_hash_is_the_hash_of_its_notes():
    samples = load_samples()
    assert sorted(samples) == ["MN-1", "MN-2", "MN-3"]
    for sample in samples.values():
        assert sample.notes_sha256 == notes_sha256(sample.notes)


def test_FR_032_matching_ignores_case_and_whitespace_but_nothing_else():
    notes = load_samples()["MN-1"].notes
    assert match_sample(notes) == "MN-1"
    assert match_sample("  " + notes.upper().replace("\n", "\r\n   ") + "\n") == "MN-1"
    assert match_sample(notes.replace("Thursday", "Friday")) is None
    assert match_sample("Met the owner. Nothing to report.") is None


@pytest.mark.parametrize(
    ("text", "product", "doc_id"),
    [
        ("Import LCs for the new suppliers", "Letters of Credit", "RD-06"),
        ("Asked about a letter of credit", "Letters of Credit", "RD-06"),
        ("needs a performance bank guarantee for a tender", "Bank Guarantees", "RD-07"),
        ("A revolving Working Capital Facility instead", "SME Working Capital Facility", "RD-08"),
        ("a term loan for the new oven line", "Term loan (SME Pricing Grid)", "RD-09"),
        ("Business credit card for the purchasing team", None, None),
        ("They called about lunch", None, None),  # "lc" only as a word
    ],
)
def test_FR_033_sales_opportunities_link_to_the_product_in_RD_06_to_RD_09(text, product, doc_id):
    link = link_product(text)
    assert (link.product if link else None, link.doc_id if link else None) == (product, doc_id)


FREE_FORM = """Met Hamad at the warehouse. They are looking for funding to buy two new forklifts.
Concern: sales dropped 20% last quarter after losing a big customer.
Interested in a term loan over 3 years.
I'll send the term loan terms next Tuesday. Hamad will share the audited accounts by 15 Jan.
Lunch was good."""


def test_AS_4_3_FR_033_the_heuristic_extractor_sorts_sentences_into_a_valid_call_report():
    raw = extract(FREE_FORM, customer_name="Khaleej Steel Fabrication", contact_name="Hamad Al Suwaidi",
                  rm_name="Omar Al Hashimi", meeting_date=MEETING)
    drafts = FollowUpExtraction.model_validate(raw)

    report = drafts.call_report
    assert any("forklifts" in n for n in report.customer_needs)
    assert [r for r in report.risks if "sales dropped" in r.lower()]
    assert [o.product_hint for o in report.sales_opportunities] == ["term loan"]
    assert [(t.due_text, t.description) for t in drafts.tasks] == [
        ("next Tuesday", "Send the term loan terms"),
        ("by 15 Jan", "Hamad will share the audited accounts"),
    ]
    assert report.summary and "Lunch" not in " ".join(report.customer_needs + report.risks)


def test_FR_035_the_heuristic_email_greets_the_contact_lists_next_steps_and_leaves_out_risks():
    drafts = FollowUpExtraction.model_validate(
        extract(FREE_FORM, customer_name="Khaleej Steel Fabrication", contact_name="Hamad Al Suwaidi",
                rm_name="Omar Al Hashimi", meeting_date=MEETING)
    )
    body = drafts.email.body
    assert body.startswith("Dear Hamad Al Suwaidi,") and body.rstrip().endswith("Omar Al Hashimi")
    assert "- I will send the term loan terms next Tuesday." in body
    assert "- Hamad will share the audited accounts by 15 Jan." in body  # named, so left as written
    assert "how a term loan can support" in body and "Pricing Grid" not in body
    assert "9 December 2026" in body
    assert "We discussed:\n- You are looking for funding to buy two new forklifts." in body  # the summary (FR-035)
    assert "dropped" not in body.lower() and "concern" not in body.lower()


def test_FR_035_internal_tasks_stay_out_of_the_email():
    notes = "Customer wants a bigger limit. I need to prepare a limit review for credit next week. I'll call them on Thursday."
    drafts = FollowUpExtraction.model_validate(
        extract(notes, customer_name="X", contact_name="Sara", rm_name="Aisha", meeting_date=MEETING)
    )
    assert len(drafts.tasks) == 2
    assert "limit review" not in drafts.email.body and "- I will call them on Thursday." in drafts.email.body


def test_FR_031_a_vtt_transcript_becomes_speaker_lines():
    vtt = """WEBVTT

NOTE recorded on site

1
00:00:01.000 --> 00:00:04.000
<v Aisha>Thanks for having me &amp; the team.</v>

2
00:00:04.500 --> 00:00:09.000 align:start
<v Rania>We need payment security
for the new suppliers.</v>
"""
    assert vtt_to_text(vtt) == "Aisha: Thanks for having me & the team.\nRania: We need payment security for the new suppliers."
