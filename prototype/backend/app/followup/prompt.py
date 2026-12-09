"""The extraction prompt, shared by the Follow-up agent and the mock that reads it."""

from __future__ import annotations

from datetime import date

NOTES_MARKER = "Meeting Notes:\n"


def extraction_prompt(*, customer_name: str, meeting_date: date, attendees: list[str], rm_name: str, notes: str) -> str:
    return (
        "Write the Follow-up Drafts for this meeting.\n"
        f"Customer: {customer_name}\n"
        f"Meeting date: {meeting_date.isoformat()}\n"
        f"Attended: {', '.join(attendees)}\n"
        f"Relationship Manager: {rm_name}\n"
        f"{NOTES_MARKER}{notes}"
    )


def notes_from_prompt(prompt: str) -> str:
    return prompt.split(NOTES_MARKER, 1)[-1]
