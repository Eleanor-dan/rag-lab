from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from rag_lab.config import Settings
from rag_lab.embed import OpenAIEmbedder
from rag_lab.store import PgVectorStore

def load_queries(path: Path) -> list[dict[str, Any]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]

def dedupe_by_source(hits: list[Any], limit: int) -> list[Any]:
    """同一文档只保留分数最高的块。

    top_k=5 时如果 5 条都来自同一篇，等于只看了 1 篇文档。
    去重后用 5 条覆盖 5 篇，召回面更宽。
    """
    seen: set[str] = set()
    kept: list[Any] = []
    for hit in hits:
        if hit.chunk.source in seen:
            continue
        seen.add(hit.chunk.source)
        kept.append(hit)
        if len(kept) >= limit:
            break

    return kept

def recall_at_k(rows:list[dict[str, Any]], k: int) -> float:
    """命中率：expected_source 出现在前 k 条里的比例。

    rows 里每行要有 rank：命中时是 1-based 名次，未命中是 None。
    """
    if not rows:
        return 0.0
    hit = sum(1 for row in rows if row["rank"] is not None and row["rank"] <= k)
    return hit / len(rows)

def evaluate_query(
    query: dict[str, Any],
    store: Any,
    embedder: Any,
    top_k: int,
    dedupe: bool,
) -> dict[str, Any]:
    vector = embedder.embed_batch(query["query"])[0]
    hits = store.search(vector, top_k = top_k * 3)
    hits = dedupe_by_source(hits, top_k) if dedupe else hits[:top_k]

    source = [hit.chunk.source for hit in hits]
    expected = query["expected_source"]
    rank = source.index(expected) + 1 if expected in source else None
    text = " ".join(hit.chunk.content for hit in hits)
    keyword_hit = all(word in text for word in query.get("expected_keywords", []))
    return {
        "id": query["id"],
        "query": query["query"],
        "rank": rank,
        "sources": source,
        "keyword_hit": keyword_hit,
        "top1_score": hits[0].score if hits else 0.0,
    }

def to_markdown(rows: list[dict[str, Any]], top_k: int, dedupe: bool, model: str) ->str:
    total = len(rows)
    recall = recall_at_k(rows, top_k)
    keyword = sum( 1 for row in rows if row["keyword_hit"])
    avg_top1 = sum(row["top1_score"] for row in rows)/max(total, 1)

    lines = [
        "# W4 检索评测",
        "",
        f"- embedding 模型：`{model}`",
        f"- 查询数：{total}",
        f"- top_k：{top_k}",
        f"- 文档去重：{'开' if dedupe else '关'}",
        f"- Recall@{top_k}：{recall:.0%}",
        f"- 关键词命中率：{keyword}/{total} = {keyword / max(total, 1):.0%}",
        f"- 平均 top1 相似度：{avg_top1:.3f}",
        "",
        "| id | 查询 | 命中排名 | 关键词 | top1 分数 | 召回来源 |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {id} | {query} | {rank} | {kw} | {score:.3f} | {sources} |".format(
                id=row["id"],
                query=row["query"],
                rank=row["rank"] if row["rank"] is not None else "未命中",
                kw="✅" if row["keyword_hit"] else "❌",
                score=row["top1_score"],
                sources=", ".join(row["sources"][:3]) or "-",
            )
        )
    return "\n".join(lines) + "\n"

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", default="evals/queries.jsonl")
    parser.add_argument("--out", default="docs/eval-w4.md")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--dedupe", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    settings = Settings()
    if not settings.api_key:
        print("RAG_API_KEY is not set.")
        return 2

    queries = load_queries(Path(args.queries))
    if args.limit:
        queries = queries[: args.limit]

    embedder = OpenAIEmbedder(settings)
    store = PgVectorStore(settings.database_url, settings.embed_dim)

    rows = []
    for query in queries:
        row = evaluate_query(query, store, embedder, args.top_k, args.dedupe)
        rows.append(row)
        print(f"{row['id']}: rank={row['rank']} kw={row['keyword_hit']} top1={row['top1_score']:.3f}")

    report = to_markdown(rows, args.top_k, args.dedupe, settings.embed_model)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(f"\nwritten to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


