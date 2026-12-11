from __future__ import annotations

import argparse
import time
from pathlib import Path

from .chunking import chunk_document
from .config import Settings
from .embed import Embedder, OpenAIEmbedder
from .loaders import load_path
from .store import PgVectorStore
from .types import Chunk, IngestStats

def build_chunks(root: Path, settings:Settings) -> tuple[list[Chunk], int]:
    docs = load_path(root)
    chunks: list[Chunk] = []
    for doc in docs:
        chunks.extend(
            chunk_document(
                doc,
                chunk_size=settings.chunk_size,
                overlap=settings.chunk_overlap,
                parent_size=settings.parent_size,
            )
        )
    return chunks, len(docs)

def ingest(
        root: Path,
        *,
        store,
        embedder: Embedder,
        settings: Settings,
        dry_run: bool = False,
) -> IngestStats:
    started = time.perf_counter()
    chunks, doc_count = build_chunks(root, settings)

    stats = IngestStats(
        documents=doc_count,
        chunks=len(chunks),
        tokens_estimate=sum(max(1, len(chunk.content) // 2) for chunk in chunks),
    )

    if dry_run:
        stats.seconds = time.perf_counter() - started
        return stats

    vectors: list[list[float]] = []
    kept: list[Chunk] = []

    for start in range(0, len(chunks), settings.embed_batch):
        batch = chunks[start: start + settings.embed_batch]
        texts = [chunk.content for chunk in batch]
        result: list[list[float]] | None = None

        for attepmpt in range(3):
            try:
                result = embedder.embed_batch(texts)
                break
            except Exception as exc:
                if attepmpt == 2:
                    stats.failed.append(f"batch {start}: {type(exc).__name__}: {exc}")

        if result:
            vectors.extend(result)
            kept.extend(batch)

    if kept:
        store.upsert(kept, vectors)

    stats.skipped = len(chunks) - len(kept)
    stats.seconds = time.perf_counter() - started
    return stats

def to_report(stats: IngestStats, root: Path) -> str:
    failed = "\n".join(f" - {item}" for item in stats.failed) or "- 无"
    return f"""#入库报告
- 语料目录：`{root}`
- 文档数：{stats.documents}
- 切分块数：{stats.chunks}
- 成功向量化：{stats.chunks - stats.skipped}
- 跳过/失败：{stats.skipped}
- 估算 token：{stats.tokens_estimate}
- 耗时：{stats.seconds:.2f}s

## 失败批次

{failed}
"""

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag-ingest", description="入库：解析 → 切分 → embedding → pgvector")
    parser.add_argument("path", nargs="?", default="docs/corpus")
    parser.add_argument("--dry_run", action="store_true", help="只统计，不调用 embedding、不写库")
    parser.add_argument("--report", help="把统计写到Markdown文件")
    args = parser.parse_args(argv)

    settings = Settings()
    root = Path(args.path).resolve()

    if not args.dry_run and not settings.api_key:
        print("RAG_API_KEY is not set")
        return 2

    store = None if args.dry_run else PgVectorStore(settings.database_url, settings.embed_dim)
    if store is not None:
        store.init_schema()
        actual = store.check_dim()
        if actual != settings.embed_dim:
            print(
                f"dimension mismatch: table={actual} config={settings.embed_dim}\n"
                "改 RAG_EMBED_DIM 或重建表（DROP TABLE chunks 后重跑 init_schema）再重灌。"
            )
            return 2

    embedder = OpenAIEmbedder(settings)
    stats = ingest(root, store=store, embedder=embedder, settings=settings, dry_run=args.dry_run)

    print(
        f"documents={stats.documents} chunks={stats.chunks} "
        f"failed={len(stats.failed)} seconds={stats.seconds:.2f}"
    )

    if args.report:
        Path(args.report).write_text(to_report(stats, root), encoding="utf-8")
        print(f"report written to {args.report}")
    return 0

def run() -> int:
    """console_scripts 入口：`rag-ingest ...`。"""
    return main()


if __name__ == "__main__":
    # 支持 `python -m rag_lab.ingest`：没有这行，模块被 -m 执行时什么也不做。
    raise SystemExit(main())

    

