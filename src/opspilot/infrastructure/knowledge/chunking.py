"""Small deterministic Markdown/text chunker with stable source locators."""

import hashlib
import re

from opspilot.application.knowledge import TextChunk

CHUNKING_VERSION = "sections-400-words-40-overlap-v1"
_MAX_WORDS = 400
_OVERLAP_WORDS = 40
_HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")


def chunk_document(content: str) -> list[TextChunk]:
    sections: list[tuple[str | None, int, list[str]]] = []
    locator: str | None = None
    start_line = 1
    lines: list[str] = []

    def flush(end_line: int) -> None:
        if lines:
            sections.append((locator, start_line, lines.copy()))

    for line_number, line in enumerate(content.splitlines(), start=1):
        heading = _HEADING.match(line)
        if heading:
            flush(line_number - 1)
            locator = heading.group(1).strip()
            start_line = line_number
            lines = [line]
        else:
            if not lines:
                start_line = line_number
            lines.append(line)
    flush(len(content.splitlines()))

    chunks: list[TextChunk] = []
    step = _MAX_WORDS - _OVERLAP_WORDS
    for section_locator, section_start, section_lines in sections:
        words: list[str] = []
        word_lines: list[int] = []
        for line_offset, line in enumerate(section_lines):
            line_words = line.split()
            words.extend(line_words)
            word_lines.extend([section_start + line_offset] * len(line_words))
        if not words:
            continue
        for offset in range(0, len(words), step):
            text = " ".join(words[offset : offset + _MAX_WORDS])
            if section_locator is None:
                end_word = min(offset + len(text.split()) - 1, len(word_lines) - 1)
                chunk_locator = f"lines:{word_lines[offset]}-{word_lines[end_word]}"
            else:
                chunk_locator = section_locator
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            chunks.append(TextChunk(digest, chunk_locator, text))
            if offset + _MAX_WORDS >= len(words):
                break
    return chunks
