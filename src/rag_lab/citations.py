from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from .types import SearchHit

@dataclass
class Citation:
    n: int
    source: str
    heading: str
    content_hash: str
    score: float
    line_start: int | None = None

    def label(self) -> str:
        line = f":{self.line_start}" if self.line_start else ""
        return f"{self.source}{line}"

def line_of(text: str, char_start: int) -> int:
    if char_start <= 0:
        return 1
    if char_start >= len(text):
        return text.count("\n") + 1
    return text.count("\n", 0, char_start) + 1

def build_citations(hits: list[SearchHit], corpus_root: Path) -> list[Citation]:
    out: list[Citation] = []
    cache: dict[str, str] = {}

    for n, hit in enumerate(hits, start=1):
        source = hit.chunk.source
        if source not in cache:
            path = corpus_root / source
            # 文件可能被删/改名；读不到就留 None，不要让引用阻断回答。
            cache[source] = path.read_text(encoding="utf-8") if path.exists() else ""

        text = cache[source]
        out.append(
            Citation(
                n=n,
                source=source,
                heading=hit.chunk.heading,
                content_hash=hit.chunk.content_hash,
                score=hit.score,
                line_start=line_of(text, hit.chunk.char_start) if text else None,
            )
        )

    return out