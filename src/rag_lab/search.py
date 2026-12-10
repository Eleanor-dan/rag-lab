from __future__ import annotations

import argparse
from .config import Settings
from .embed import OpenAIEmbedder
from .store import PgVectorStore

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag-search", description="向量搜索")
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--source-prefix", help="只看某个目录例如 docs/corpus/ops")
    args = parser.parse_args(argv)

    settings = Settings()
    if not settings.api_key:
        print("RAG_API_KEY is not set")
        return 2

    embedder = OpenAIEmbedder(settings)
    store = PgVectorStore(settings.database_url, settings.embed_dim)

    vector = embedder.embed_batch([args.query])[0]
    hits = store.search(vector, top_k=args.top_k, source_prefix=args.source_prefix)

    if not hits:
        print("no hits")
        return 0

    for rank, hit in enumerate(hits, start=1):
        chunk = hit.chunk
        print(f"\n#{rank} score={hit.score:.4f} {chunk.source} [{chunk.heading}]")
        print(chunk.content[:300].replace("\n", " "))

    return 0

def run() -> int:
    """console_scripts 入口：`rag-search ...`。"""
    return main()


if __name__ == "__main__":
    raise SystemExit(main())