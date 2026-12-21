from __future__ import annotations

import json
from pathlib import Path

from rag_lab.config import Settings
from rag_lab.embed import OpenAIEmbedder
from rag_lab.hybrid import HybridRetriever, BM25Index
from rag_lab.store import PgVectorStore
from rag_lab.rerank import HeuristicReranker

def load_queries() -> list[dict]:
    text = Path("evals/queries.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]

def recall(retriever, queries: list[dict], k: int = 5) -> float:
    hit = 0

    for query in queries:
        expected = query["expected_source"]
        sources = [h.chunk.source for h in retriever.retrieve(query["query"], top_k=k)]
        if expected in sources:
            hit += 1

    return hit/len(queries)

def main() -> int:
    settings = Settings()
    store = PgVectorStore(settings.database_url, settings.embed_dim)
    embedder = OpenAIEmbedder(settings)
    bm25 = BM25Index(store.all_chunks())
    queries = load_queries()

    configs: dict[str, dict] = {
        "vector": {"mode": "vector"},
        "bm25": {"mode": "bm25"},
        "hybrid": {"mode": "hybrid"},
        "hybrid+rerank": {"mode": "hybrid", "reranker": HeuristicReranker()}

    }

    for name, kwargs in configs.items():
        retriever = HybridRetriever(
            embedder = embedder,
            store = store,
            bm25 = bm25,
            **kwargs
        )
        print(f"{name:8s} Recall@5 = {recall(retriever, queries):.3f}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())


