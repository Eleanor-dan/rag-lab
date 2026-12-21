from __future__ import annotations
from dataclasses import dataclass, field

@dataclass
class Document:
    source: str
    title: str
    text: str

@dataclass
class Chunk:
    content: str
    source: str
    heading: str = ""
    ord: int = 0
    char_start: int = 0
    char_end: int = 0
    parent_id: str | None = None
    content_hash: str = ""

@dataclass
class SearchHit:
    chunk: Chunk
    score: float
    raw_score: float = 0.0

@dataclass
class IngestStats:
    documents: int = 0
    chunks: int = 0
    skipped: int = 0
    tokens_estimate: int = 0
    seconds: float = 0.0
    failed: list[str] = field(default_factory=list)