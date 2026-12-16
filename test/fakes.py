from __future__ import annotations

import hashlib
from dataclasses import dataclass

from rag_lab.types import Chunk, SearchHit

def make_hit(
    content: str,
    *,
    source: str = "ops/pgvector.md",
    heading: str = "常见错误",
    score: float = 0.8,
    char_start: int = 0,
) -> SearchHit:
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]
    chunk = Chunk(
        content=content,
        source=source,
        heading=heading,
        content_hash=digest,
        char_start=char_start,
        char_end=char_start+len(content)
    )
    return SearchHit(chunk=chunk, score=score)

class FakeLLM:
    def __init__(self, replies: list[str]) -> None:
        self.replies = list(replies)
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]], **_:object) -> str:
        self.calls.append(messages)
        if not self.replies:
            return "资料中没有相关内容"
        return self.replies.pop(0)

class FakeRetriever:
    def __init__(self, hits: list[SearchHit]) -> None:
        self._hits = hits
        self.queries: list[str] = []

    def retrieve(self, query: str, top_k: int = 5) -> list[SearchHit]:
        self.queries.append(query)
        return self._hits[:top_k]
