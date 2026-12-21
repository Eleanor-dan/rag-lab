from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from .types import Chunk, SearchHit

_ASCII_WORD = re.compile(r"[A-Za-z0-9_]+")
_CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")

def tokenize(text: str) -> list[str]:
    tokens =[word.lower() for word in _ASCII_WORD.findall(text)]

    for run in _CJK_RUN.findall(text):
        if len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i: i+2] for i in range(len(run)-1))
    return tokens

class BM25Index:
    def __init__(self, chunks: list[Chunk], *, k1: float = 1.2, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1 = k1
        self.b = b

        self._docs = [tokenize(chunk.heading + " " + chunk.content) for chunk in chunks]
        self._avgdl = sum(len(d) for d in self._docs) / max(len(self._docs), 1)

        df: Counter[str] = Counter()
        for doc in self._docs:
            df.update(set(doc))

        n = len(self._docs)
        self._idf = {
            str: math.log(1 + (n - count + 0.5)/ (count + 0.5))
            for str, count in df.items()
        }

    def search(self, query: str, top_k: int = 20) -> list[tuple[Chunk, float]]:
        q_terms = tokenize(query)
        scored: list[tuple[float, int]] = []

        for index, doc in enumerate(self._docs):
            tf = Counter(doc)
            dl = len(doc) or 1
            score = 0.0

            for term in q_terms:
                if term not in tf:
                    continue
                idf = self._idf.get(term, 0.0)
                freq = tf[term]

                denom = freq + self.k1 * (1 - self.b + self.b * dl / self._avgdl)
                score += idf * freq * (self.k1 + 1) / denom
            if score > 0:
                scored.append((score, index))

        scored.sort(key=lambda item: (-item[0], item[1]))
        return [(self.chunks[index], score) for score, index in scored[: top_k]]

def rrf_fuse(
        rankings: list[list[str]],
        *,
        k: int = 60
) -> list[tuple[str, float]]:
    scores: dict[str, float] = defaultdict(float)

    for ranking in rankings:
        for index, doc in enumerate(ranking, start=1):
            scores[doc] += 1 / (k + index)

    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))

class HybridRetriever:
    """
    mode:
      - "vector"：只走向量
      - "bm25"  ：只走关键词
      - "hybrid"：两路各取 recall_k，再 RRF
    """

    def __init__(
        self,
        *,
        embedder,
        store,
        bm25: BM25Index,
        mode: str = "hybrid",
        reranker = None,
        recall_k: int = 20,
        rrf_k: int = 60,
    ) -> None:
        self.embedder = embedder
        self.store = store
        self.bm25 = bm25
        self.mode = mode
        self.reranker = reranker
        self.scoring = "rerank" if reranker is not None else mode
        self.recall_k = recall_k
        self.rrf_k = rrf_k

    def _by_hash(self, chunks: list[Chunk]) -> dict[str, Chunk]:
        return {chunk.content_hash: chunk for chunk in chunks}

    def _retrieve_inner(self, query: str, top_k: int = 5) -> list[SearchHit]:
        rankings: list[list[str]] = []
        raw: dict[str, float] = {}
        lexical_scores: dict[str, float] = {}
        pool: dict[str, Chunk] = {}

        if self.mode in {"vector", "hybrid"}:
            vector = self.embedder.embed_batch([query])[0]
            hits = self.store.search(vector, top_k = self.recall_k)
            rankings.append([hit.chunk.content_hash for hit in hits])
            for hit in hits:
                raw[hit.chunk.content_hash] = hit.score
                pool[hit.chunk.content_hash] = hit.chunk

        if self.mode in {"bm25", "hybrid"}:
            lexical = self.bm25.search(query, top_k=self.recall_k)
            rankings.append([chunk.content_hash for chunk, _ in lexical])
            for chunk, score in lexical:
                lexical_scores[chunk.content_hash] = score
                pool.setdefault(chunk.content_hash, chunk)

        if not rankings:
            return []

        if len(rankings) == 1:
            ids = rankings[0]
            scores = lexical_scores if self.mode == "bm25" else raw
            return [
                SearchHit(chunk=pool[i], score=scores.get(i, 0.0), raw_score=raw.get(i, 0.0))
                for i in ids[: top_k]
            ]

        fused = rrf_fuse(rankings, k=self.rrf_k)
        return [
            SearchHit(chunk=pool[doc_id], score=score, raw_score=raw.get(doc_id, 0.0))
            for doc_id, score in fused[:top_k]
        ]
    
    def retrieve(self, query: str, top_k: int = 5) -> list[SearchHit]:
        hits = self._retrieve_inner(query, top_k = max(top_k, self.recall_k))
        if self.reranker is None:
            return hits[: top_k]
        else:
            return self.reranker.rerank(query, hits, top_k)


