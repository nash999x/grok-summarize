"""Build the summarization prompt, clean up Grok's reply, format it.

A summary has a TL;DR line, key points as bullets, and (for medium and
detailed) a short "Why it matters" section:

    TL;DR: Small tools are winning because they do one thing well.

    - Point one.
    - Point two.

    ## Why it matters

    One or two sentences on why the reader should care.
"""

from __future__ import annotations

import re

LENGTHS = ("short", "medium", "detailed")
FORMATS = ("markdown", "text")

_LENGTH_NOTES = {
    "short": (
        "Keep it very brief: one TL;DR sentence and at most 3 bullet "
        "points. No \"Why it matters\" section."
    ),
    "medium": (
        "Write one TL;DR sentence, then 4-6 bullet points covering the "
        "key points, then a short \"Why it matters\" section of 1-2 "
        "sentences."
    ),
    "detailed": (
        "Write one TL;DR sentence, then 7-10 bullet points covering the "
        "key points in depth, then a \"Why it matters\" section of 2-3 "
        "sentences."
    ),
}

_SYSTEM_PROMPT = (
    "You summarize long text. Reply with only the summary, no extra "
    "commentary and no preamble. Start with a line \"TL;DR: \" followed "
    "by one sentence. Then list the key points as bullet points, one per "
    "line, each starting with \"- \". Then, unless the length is short, "
    "add a section headed \"## Why it matters\" with a short paragraph. "
    "Use only facts from the text; do not invent details."
)


def build_messages(text: str, length: str = "medium") -> list[dict]:
    """Return the chat messages that ask Grok to summarize `text`."""
    if length not in LENGTHS:
        raise ValueError(f"unknown length {length!r}; expected one of {LENGTHS}")
    return [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Summarize this text at {length} length.\n"
                f"{_LENGTH_NOTES[length]}\n\n"
                f"{text}"
            ),
        },
    ]


def _strip_code_fences(text: str) -> str:
    """Remove a surrounding ```...``` fence, if the reply has one."""
    cleaned = text.strip()
    match = re.match(r"```(?:\w+)?\s*\n?(.*?)\s*```$", cleaned, re.DOTALL)
    if match:
        return match.group(1).strip()
    return cleaned


def parse_summary(text: str) -> str:
    """Clean Grok's reply into a plain summary.

    Strips markdown code fences and surrounding blank lines, and drops a
    leading "Summary:" label if the model added one. Returns an empty
    string when there is nothing usable.
    """
    cleaned = _strip_code_fences(text or "")
    lines = [line.rstrip() for line in cleaned.splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and re.match(r"(?i)^summary\s*:\s*$", lines[0]):
        lines.pop(0)
        while lines and not lines[0].strip():
            lines.pop(0)
    return "\n".join(lines).strip()


def _strip_markdown(text: str) -> str:
    """Remove light markdown for the plain-text format."""
    out = []
    for line in text.splitlines():
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = line.replace("**", "").replace("__", "")
        line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
        out.append(line)
    return "\n".join(out)


def format_summary(summary: str, length: str = "medium",
                   fmt: str = "markdown", max_bullets: int | None = None) -> str:
    """Render the parsed summary in the requested length and format.

    "short" keeps the TL;DR line and at most 3 bullets, and drops the
    "Why it matters" section. "medium" and "detailed" keep the whole
    summary. `max_bullets` caps the number of bullet points kept, and
    overrides the short-length cap of 3 when given. The result always
    ends with one newline.
    """
    if length not in LENGTHS:
        raise ValueError(f"unknown length {length!r}; expected one of {LENGTHS}")
    if fmt not in FORMATS:
        raise ValueError(f"unknown format {fmt!r}; expected one of {FORMATS}")
    if max_bullets is not None and max_bullets < 1:
        raise ValueError("max_bullets must be at least 1")
    parsed = parse_summary(summary)
    if not parsed:
        return ""
    cap = max_bullets if max_bullets is not None else (3 if length == "short" else None)
    lines = parsed.splitlines()
    kept: list[str] = []
    bullets = 0
    for line in lines:
        stripped = line.strip()
        if length == "short" and stripped.lower().startswith("## why it matters"):
            break
        if stripped.startswith("- "):
            bullets += 1
            if cap is not None and bullets > cap:
                continue
        kept.append(line)
    parsed = "\n".join(kept).strip()
    if fmt == "text":
        parsed = _strip_markdown(parsed)
    return parsed + "\n"
