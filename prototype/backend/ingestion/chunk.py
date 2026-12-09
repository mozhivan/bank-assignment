"""Stage 3: passages along headings (plan §5.10). A section stays whole up to about 500 tokens;
a longer one is split at paragraph boundaries with about 60 tokens of overlap. Tokens are
approximated as words x 1.3."""

from __future__ import annotations

from dataclasses import dataclass

from ingestion.parse import ParsedSection

MAX_TOKENS = 500
OVERLAP_TOKENS = 60


def estimate_tokens(text: str) -> int:
    return round(len(text.split()) * 1.3)


@dataclass(frozen=True)
class Chunk:
    section_path: str
    text: str
    tokens: int


def _split_long(paragraph: str) -> list[str]:
    """A single paragraph over the limit is cut into word windows."""
    words = paragraph.split()
    size = int(MAX_TOKENS / 1.3)
    return [" ".join(words[i : i + size]) for i in range(0, len(words), size)]


def chunk_section(section: ParsedSection) -> list[Chunk]:
    paragraphs = [piece for p in section.paragraphs for piece in
                  (_split_long(p) if estimate_tokens(p) > MAX_TOKENS else [p])]
    chunks: list[list[str]] = []
    current: list[str] = []
    for paragraph in paragraphs:
        if current and estimate_tokens("\n".join([*current, paragraph])) > MAX_TOKENS:
            chunks.append(current)
            # Carry trailing paragraphs into the next chunk, up to the overlap budget.
            overlap: list[str] = []
            for previous in reversed(current):
                if estimate_tokens("\n".join([previous, *overlap])) > OVERLAP_TOKENS:
                    break
                overlap.insert(0, previous)
            current = overlap
        current.append(paragraph)
    if current:
        chunks.append(current)
    return [Chunk(section.section_path, "\n".join(c), estimate_tokens("\n".join(c))) for c in chunks]


def chunk(sections: list[ParsedSection]) -> list[Chunk]:
    return [c for section in sections for c in chunk_section(section)]
