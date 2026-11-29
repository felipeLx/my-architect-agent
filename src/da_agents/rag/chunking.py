"""Split documents into chunks. Markdown splits on headings first, code on blank lines."""

import re
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt", ".rst", ".py", ".sql", ".yaml", ".yml", ".json"}
MAX_CHARS = 1800
OVERLAP = 200


def split_markdown_sections(text: str) -> list[str]:
    """Split at headings (#, ##, ###) keeping the heading with its body."""
    parts = re.split(r"(?m)^(?=#{1,3} )", text)
    return [p.strip() for p in parts if p.strip()]


def window(text: str, max_chars: int = MAX_CHARS, overlap: int = OVERLAP) -> list[str]:
    """Cut long text into overlapping windows, preferring paragraph breaks."""
    if len(text) <= max_chars:
        return [text]
    chunks, start = [], 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            brk = text.rfind("\n\n", start + max_chars // 2, end)
            if brk != -1:
                end = brk
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in chunks if c]


def chunk_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    sections = split_markdown_sections(text) if path.suffix in {".md", ".rst"} else [text]
    out: list[str] = []
    for s in sections:
        out.extend(window(s))
    return out
