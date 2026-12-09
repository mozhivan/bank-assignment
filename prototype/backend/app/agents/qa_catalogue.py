"""The predefined question catalogue (spec §8, FR-020, FR-021): `llm/scripts/qa/catalogue.yaml`
for topics, Arabic labels, follow-ups and policy owners, and `PQ-xx.yaml` for each question's
English text and expected sources. Questions are asked only by ID; there is no free text."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from pathlib import Path

import yaml

QA_DIR = Path(__file__).resolve().parents[1] / "llm" / "scripts" / "qa"


@dataclass(frozen=True)
class Question:
    id: str
    topic: str
    question: str
    label_ar: str
    followups: tuple[str, ...]
    policy_owner: str


@dataclass(frozen=True)
class Topic:
    topic: str
    topic_ar: str
    questions: tuple[Question, ...]


@dataclass(frozen=True)
class Catalogue:
    topics: tuple[Topic, ...]

    @property
    def by_id(self) -> dict[str, Question]:
        return {q.id: q for t in self.topics for q in t.questions}


@cache
def load_catalogue(directory: Path = QA_DIR) -> Catalogue:
    raw = yaml.safe_load((directory / "catalogue.yaml").read_text(encoding="utf-8"))
    texts = {
        s["id"]: s["question"]
        for s in (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(directory.glob("PQ-*.yaml")))
    }
    topics = tuple(
        Topic(
            topic=t["topic"],
            topic_ar=t["topic_ar"],
            questions=tuple(
                Question(
                    id=q["id"], topic=t["topic"], question=texts[q["id"]], label_ar=q["label_ar"],
                    followups=tuple(q["followups"]), policy_owner=q.get("policy_owner", t["policy_owner"]),
                )
                for q in t["questions"]
            ),
        )
        for t in raw["topics"]
    )
    catalogue = Catalogue(topics)
    ids = [q.id for t in topics for q in t.questions]
    if sorted(ids) != sorted(texts) or len(ids) != len(set(ids)):
        raise ValueError(f"catalogue.yaml and the PQ scripts disagree: {sorted(set(ids) ^ set(texts))}")
    if unknown := {f for t in topics for q in t.questions for f in q.followups} - set(ids):
        raise ValueError(f"unknown follow-up questions: {sorted(unknown)}")
    return catalogue
