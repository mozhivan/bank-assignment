"""Uploaded transcripts to plain notes (FR-031): a `.vtt` file becomes one `Speaker: text` line
per cue, with timings, cue numbers, NOTE/STYLE/REGION blocks and markup removed."""

from __future__ import annotations

import html
import re

_VOICE = re.compile(r"<v(?:\.[\w.-]+)?\s+([^>]+)>")
_TAG = re.compile(r"</?[^>]+>")


def vtt_to_text(vtt: str) -> str:
    lines: list[str] = []
    blocks = re.split(r"\n\s*\n", vtt.replace("\r\n", "\n").replace("\r", "\n").strip())
    for block in blocks:
        rows = block.split("\n")
        if rows[0].startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        timing = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if timing is None:
            continue
        text = " ".join(r.strip() for r in rows[timing + 1:] if r.strip())
        voice = _VOICE.search(text)
        text = html.unescape(_TAG.sub("", text)).strip()
        if text:
            lines.append(f"{voice.group(1).strip()}: {text}" if voice else text)
    return "\n".join(lines)
