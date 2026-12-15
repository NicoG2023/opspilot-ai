"""Deterministic Markdown/text chunking with version-relative section locators."""

import hashlib
import re

from opspilot.application.knowledge import TextChunk

CHUNKING_VERSION = "sections-400-40-line-locators-v2"
_MAX_WORDS = 400
_OVERLAP_WORDS = 40
_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+|$)(.*?)\s*$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def _heading(line: str) -> bool:
    match = _HEADING.match(line)
    if match is None:
        return False
    title = re.sub(r"[ \t]+#+[ \t]*$", "", match.group(2)).strip()
    return bool(title)


def chunk_document(content: str) -> list[TextChunk]:
    sections: list[tuple[int, int, list[str], bool]] = []
    start_line = 1
    lines: list[str] = []
    is_heading_section = False
    fence_char: str | None = None
    fence_size = 0

    def flush(end_line: int) -> None:
        if not lines:
            return
        while end_line >= start_line and not lines[end_line - start_line].strip():
            end_line -= 1
        if end_line >= start_line:
            sections.append((start_line, end_line, lines.copy(), is_heading_section))

    for line_number, line in enumerate(content.splitlines(), start=1):
        fence = _FENCE.match(line)
        if fence_char is None and fence is not None:
            fence_char, fence_size = fence.group(1)[0], len(fence.group(1))
        elif fence_char is not None:
            closer = re.match(r"^ {0,3}(`+|~+)[ \t]*$", line)
            if (
                closer is not None
                and closer.group(1)[0] == fence_char
                and len(closer.group(1)) >= fence_size
            ):
                fence_char = None
                fence_size = 0

        if fence_char is None and _heading(line):
            flush(line_number - 1)
            start_line = line_number
            lines = [line]
            is_heading_section = True
        else:
            if not lines:
                start_line = line_number
                is_heading_section = False
            lines.append(line)
    flush(len(content.splitlines()))

    chunks: list[TextChunk] = []
    step = _MAX_WORDS - _OVERLAP_WORDS
    for section_start, section_end, section_lines, is_heading in sections:
        words: list[str] = []
        word_lines: list[int] = []
        for line_offset, line in enumerate(section_lines):
            line_words = line.split()
            words.extend(line_words)
            word_lines.extend([section_start + line_offset] * len(line_words))
        if not words:
            continue
        section_locator = f"lines:{section_start}-{section_end}"
        for offset in range(0, len(words), step):
            text = " ".join(words[offset : offset + _MAX_WORDS])
            if is_heading:
                locator = section_locator
            else:
                end_word = min(offset + len(text.split()) - 1, len(word_lines) - 1)
                locator = f"lines:{word_lines[offset]}-{word_lines[end_word]}"
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            chunks.append(TextChunk(digest, locator, text))
            if offset + _MAX_WORDS >= len(words):
                break
    return chunks
