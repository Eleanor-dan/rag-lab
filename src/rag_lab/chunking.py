from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from .types import Document, Chunk

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)

@dataclass
class Section:
    heading: str
    body:str
    offset: int

def _hash(*parts: str):
    joined = "\x1f".join(parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]

def split_sections(doc: Document) -> list[Section]:
    text = doc.text
    matches = list(_HEADING.finditer(text))
    if not matches:
        return[Section(heading=doc.title, body=text, offset=0)]

    sections: list[Section] = []

    if matches[0].start() > 0:
        preamble = text[: matches[0].start()]
        if preamble.strip():
            sections.append(Section(heading=doc.title, body=preamble, offset=0))

    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index+1].start() if index+1 < len(matches) else len(text)
        body = text[start:end]
        if body.strip():
            sections.append(Section(heading=match.group(2).strip(), body=body, offset=start))

    return sections

def _avoid_code_fence(text: str, start: int, end: int) -> int:
    if text[: end].count("```") % 2 == 0:
        return end

    closing = text.find("```", end)
    return closing + 3 if closing != -1 else len(text)

def _avoid_table(text: str, end:int) -> int:
    line_start = text.rfind("\n",0, end) + 1
    if not text[line_start: end].lstrip().startswith("|"):
        return end

    position = end
    while True:
        newline = text.find("\n", position)
        if newline == -1:
            return len(text)
        new_start = newline + 1
        new_end = text.find("\n", new_start)
        next_line = text[new_start: new_end if new_end != -1 else len(text)]
        if next_line.lstrip().startswith("|"):
            position = new_start
            continue
        return newline

def _window(text: str, size: int, overlap: int) -> list[tuple[int, int, str]]:
    n = len(text)
    if n == 0:
        return []

    overlap = min(overlap, size//2)
    out: list[tuple[int, int, str]] = []
    start = 0

    while start < n:
        end = min(start + size, n)
        if end < n:
            cut = text.rfind("\n\n", start+ int(size*0.6), end)
            if cut > start:
                end = cut
            end = _avoid_code_fence(text, start, end)
            end = _avoid_table(text, end)

        piece = text[start: end].strip()
        if piece:
            out.append((start, end, piece))

        if end >= n:
            break

        start = max(end - overlap, start + 1)
        if text[: start].count("```") % 2 == 1:
            closing = text.find("```", start)
            start = closing + 3 if closing != -1 else n

    return out

def chunk_document(
        doc: Document,
        *,
        chunk_size: int = 400,
        overlap: int = 60,
        parent_size: int = 1200,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    order = 0

    for section in split_sections(doc):
        for p_start, p_end, p_text in _window(section.body, parent_size, 0):
            parent_id = _hash(doc.source, section.heading, str(p_start), p_text)

            for c_start, c_end, c_text in _window(p_text, chunk_size, overlap):
                chunks.append(
                    Chunk(
                        content=c_text,
                        source = doc.source,
                        heading=section.heading,
                        ord=order,
                        char_start=section.offset + p_start + c_start,
                        char_end=section.offset + p_start + c_end,
                        parent_id=parent_id,
                        content_hash=_hash(doc.source, section.heading, str(order), c_text),
                    )
                )
                order += 1

    return chunks
