"""The heuristic extractor the mock uses for Meeting Notes that aren't one of the samples
(FR-032, AS-4.3, plan §5.5), and the date resolution every Follow-up uses (FR-034).

- Sentences are sorted with keyword lexicons: needs, risks, tasks (an action said as a commitment,
  or with a date) and Sales Opportunities (a product from RD-06 to RD-09 is named).
- Dates are found with a phrase pattern and resolved against the meeting date with `dateparser`,
  plus rules for "end of (next) week/month". The UAE working week ends on Friday, so a date that
  falls on a Saturday or Sunday moves to the Monday.
- The email greets the Contact, thanks them for the meeting and lists the customer-facing next
  steps. Risks and internal tasks are never in it (FR-035).
"""

from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timedelta
from typing import Any

import dateparser

from app.followup.products import link_product

WEEKDAY = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
ORDINAL = r"\d{1,2}(?:st|nd|rd|th)?"
DATE_PHRASE = re.compile(
    r"\b(?:(?:by|before|on|until|till|no later than)\s+)?(?:the\s+)?(?:"
    rf"end of (?:the |this |next )?(?:week|month)"
    rf"|(?:this|next)\s+(?:{WEEKDAY}|week|month)"
    rf"|{WEEKDAY}|today|tomorrow"
    r"|(?:in|within)\s+\d+\s+(?:days?|weeks?)"
    rf"|{ORDINAL}(?:\s+of)?\s+{MONTH}|{MONTH}\s+{ORDINAL}|\d{{1,2}}(?:st|nd|rd|th)"
    r")\b",
    re.I,
)
_PREFIX = re.compile(r"^(?:by|before|on|until|till|no later than|due)\s+", re.I)

NEED = re.compile(r"\b(?:needs?|looking for|wants?|asked (?:about|for)|asks (?:about|for)|interested in|would like|requires?|plans? to|planning)\b", re.I)
RISK = re.compile(
    r"\b(?:concerns?|concerned|worried|risks?|delay(?:s|ed)?|overdue|late payments?|arrears|disputes?|above (?:its|the) limit"
    r"|over (?:the )?limit|breach(?:ed)?|declin(?:e|ed|ing)|dropp(?:ed|ing)|lost|losing|depend(?:s|ent|ence)? on"
    r"|single supplier|one supplier|ownership change|new shareholder|litigation|bounced)\b",
    re.I,
)
ACTION = re.compile(r"\b(?:send|share|prepare|collect|follow up|call|arrange|schedule|set up|start|submit|provide|update|review|visit|meet)\b", re.I)
COMMITMENT = re.compile(r"\b(?:i'll|i will|we'll|we will|he'll|he will|she'll|she will|they'll|they will|will|need to|must|to do|promised|next step)\b", re.I)
INTERNAL = re.compile(r"\b(?:credit assessment|credit review|limit review|credit committee|internal|escalate|risk)\b", re.I)
_LEAD = re.compile(r"^(?:next steps?:\s*|also,?\s+|then,?\s+|please\s+|i'll\s+|i will\s+|we'll\s+|we will\s+|i need to\s+|we need to\s+)", re.I)


def _weekday_shift(d: date) -> date:
    return d + timedelta(days=(7 - d.weekday()) % 7) if d.weekday() >= 5 else d


def _friday_on_or_after(d: date) -> date:
    return d + timedelta(days=(4 - d.weekday()) % 7)


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def resolve_due_date(text: str, meeting_date: date) -> date | None:
    """A due date from a phrase such as "by Thursday" or "15 Jan", counted from the meeting date."""
    phrase = _PREFIX.sub("", text.strip().rstrip(".").lower())
    phrase = re.sub(r"^the\s+", "", phrase)
    if not phrase:
        return None
    if m := re.fullmatch(r"end of (?:the |this )?(week|month)", phrase):
        found = _friday_on_or_after(meeting_date) if m.group(1) == "week" else _month_end(meeting_date.year, meeting_date.month)
    elif m := re.fullmatch(r"end of next (week|month)", phrase):
        if m.group(1) == "week":
            found = _friday_on_or_after(meeting_date) + timedelta(days=7)
        else:
            nxt = meeting_date.replace(day=1) + timedelta(days=32)
            found = _month_end(nxt.year, nxt.month)
    elif m := re.fullmatch(r"(?:in|within)\s+(\d+)\s+(day|week)s?", phrase):
        found = meeting_date + timedelta(days=int(m.group(1)) * (7 if m.group(2) == "week" else 1))
    else:
        parsed = dateparser.parse(
            phrase,
            languages=["en"],
            settings={
                "RELATIVE_BASE": datetime.combine(meeting_date, datetime.min.time()),
                "PREFER_DATES_FROM": "future",
                "DATE_ORDER": "DMY",
            },
        )
        if parsed is None:
            return None
        found = parsed.date()
    return _weekday_shift(found) if found >= meeting_date else None


def find_due_text(sentence: str) -> str | None:
    m = DATE_PHRASE.search(sentence)
    return m.group(0) if m else None


def split_sentences(notes: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", notes)
    return [re.sub(r"^[-*•]\s*", "", p).strip() for p in parts if p.strip(" -*•\t")]


def _clean(sentence: str) -> str:
    return sentence.strip().rstrip(".").strip()


def _task_description(sentence: str, due_text: str | None) -> str:
    text = _LEAD.sub("", _clean(sentence))
    if due_text:
        text = text.replace(due_text, "")
    text = re.sub(r"\s{2,}", " ", text).strip(" ,;-")
    return text[:1].upper() + text[1:]


IMPERATIVE = re.compile(rf"^(?:(?:also|then|and|please)[,]?\s+)?{ACTION.pattern}", re.I)


def _is_task(sentence: str) -> bool:
    """An action said as a commitment ("I'll send", "they will share"), with a date, or as an
    instruction ("Follow up on ...")."""
    return bool(IMPERATIVE.search(sentence)) or (
        bool(ACTION.search(sentence)) and bool(COMMITMENT.search(sentence) or find_due_text(sentence))
    )


def _long_date(d: date) -> str:
    return f"{d.day} {d:%B %Y}"


_THEY = re.compile(r"^(?:they|he|she)(?: will|'ll)\s+", re.I)


def _for_the_customer(step: str) -> str:
    """A task as the email states it: the Customer's own as "You will ...", the RM's as "I will ..."."""
    if _THEY.match(step):
        return _THEY.sub("You will ", step)
    if ACTION.match(step):
        return "I will " + step[:1].lower() + step[1:]
    return step


def _addressed(sentence: str) -> str:
    """A note about the Customer as said to them: "They are looking for ..." → "You are looking for ..."."""
    return re.sub(r"^they\b", "You", sentence, flags=re.I)


def email_template(
    *, contact_name: str, rm_name: str, meeting_date: date, discussed: list[str], products: list[str], steps: list[tuple[str, str]]
) -> dict[str, str]:
    """`discussed`: the Customer's needs, the meeting summary the email may share (never risks);
    `steps`: (description, due text) of the customer-facing tasks."""
    lines = [f"Dear {contact_name},", "", f"Thank you for meeting with me on {_long_date(meeting_date)}."]
    if discussed:
        lines += ["", "We discussed:"] + [f"- {_addressed(d)}." for d in discussed]
    if products:
        lines += ["", f"As discussed, we will look at how {' and '.join(dict.fromkeys(products))} can support your plans."]
    if steps:
        lines += ["", "Agreed next steps:"] + [f"- {_for_the_customer(d)}{f' {due}' if due else ''}." for d, due in steps]
    lines += ["", "Kind regards,", rm_name]
    return {"subject": f"Follow-up to our meeting on {_long_date(meeting_date)}", "body": "\n".join(lines)}


def extract(notes: str, *, customer_name: str, contact_name: str, rm_name: str, meeting_date: date) -> dict[str, Any]:
    """A `FollowUpExtraction` (as a dict) from free-form notes."""
    sentences = split_sentences(notes)
    needs, risks, opportunities, tasks, products = [], [], [], [], []
    for sentence in sentences:
        task = _is_task(sentence)
        if task:
            due = find_due_text(sentence)
            tasks.append({"description": _task_description(sentence, due), "due_text": due or "", "owner_hint": None})
        if RISK.search(sentence):
            risks.append(_clean(sentence))
        elif NEED.search(sentence) and not task:
            needs.append(_clean(sentence))
        if (link := link_product(sentence)) and not task:
            opportunities.append({"product_hint": link.matched.lower(), "description": _clean(sentence)})
            products.append(link.plain_name)
    summary = " ".join(sentences[:2])[:400] or f"Meeting with {customer_name}."
    steps = [(t["description"], t["due_text"]) for t in tasks if not INTERNAL.search(t["description"])]
    return {
        "call_report": {
            "summary": summary, "customer_needs": needs, "sales_opportunities": opportunities, "risks": risks,
        },
        "tasks": tasks,
        "email": email_template(contact_name=contact_name, rm_name=rm_name, meeting_date=meeting_date,
                                discussed=needs, products=products, steps=steps),
    }
