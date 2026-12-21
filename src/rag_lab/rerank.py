from __future__ import annotations

from typing import Protocol
from .hybrid import tokenize
from .types import SearchHit

class Reranker(Protocol):
    def rerank(self, query: str, hits: list[SearchHit], top_n: int = 5) -> SearchHit: ...

class HeuristicReranker:
    """不花钱的下限。

    这不是“凑合”：它把“精确词命中 / 标题命中 / 长度合理 / 同节佐证”
    四条人工经验固化下来。真实 rerank 服务挂掉时，它就是降级路径。
    """

    def rerank(self, query: str, hits: list[SearchHit], top_n: int = 5) -> list[SearchHit]:
        q_terms = set(tokenize(query))

        def score(hit: SearchHit) -> float:
            doc_terms = set(tokenize(hit.chunk.content))
            heading_terms = set(tokenize(hit.chunk.heading))

            overlap = len(q_terms & doc_terms) / max(len(q_terms), 1)
            heading_hit = 1.0 if q_terms & heading_terms else 0.0
            length_ok = 1.0 - min(abs(len(hit.chunk.content) - 400) / 800, 1.0)
            same_parent = 0.2 if any(
                other.chunk.parent_id == hit.chunk.parent_id
                and other.score > hit.score
                for other in hits
            ) else 0.0

            return 0.4 * overlap + 0.3 * heading_hit + 0.1 * length_ok + same_parent

        ordered = sorted(hits, key=lambda hit: (-score(hit), hit.chunk.content_hash))
        return ordered[:top_n]

class HttpReranker:
    def __init__(
        self,
        *,
        url: str,
        api_key: str,
        model: str,
        timeout: float = 3.0,
        client = None,
    ) -> None:
        self.url = url
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.client = client

    def post(self, payload: dict) -> dict:
        import httpx

        client = self.client or httpx
        resp = client.post(
            self.url,
            json = payload,
            headers = {"Authorization": f"Bearer{self.api_key}"},
            timeout = self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def rerank(self, query: str, hits: list[SearchHit], top_n: int = 5) -> list[SearchHit]:
        if not hits:
            return []

        try:
            data = self.post(
                {
                    "model": self.model,
                    "query": query,
                    "documents": [hit.chunk.content for hit in hits],
                    "top_k": min(top_n, len(hits)),
                }
            )

            result = data.get("result") or []
            ordered: list[SearchHit] = []
            for item in result:
                hit = hits[int(item["index"])]
                hit.score = float(item.get("relevance_score", 0.0))
                ordered.append(hit)
            return ordered[: top_n]
        except Exception:
            return hits[:top_n]
        
                