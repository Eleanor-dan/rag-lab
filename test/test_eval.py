from __future__ import annotations

from types import SimpleNamespace

from evals.run_eval import dedupe_by_source, recall_at_k, to_markdown


def hit(source: str, score: float) -> SimpleNamespace:
    return SimpleNamespace(chunk=SimpleNamespace(source=source), score=score)


def test_dedupe_keeps_best_chunk_per_source() -> None:
    hits = [hit("a.md", 0.9), hit("a.md", 0.8), hit("b.md", 0.7)]

    kept = dedupe_by_source(hits, limit=5)

    assert [item.chunk.source for item in kept] == ["a.md", "b.md"]
    assert kept[0].score == 0.9


def test_dedupe_respects_limit() -> None:
    hits = [hit(f"{name}.md", 0.5) for name in "abcde"]

    assert len(dedupe_by_source(hits, limit=3)) == 3


def test_recall_at_k_counts_only_ranks_within_k() -> None:
    rows = [{"rank": 1}, {"rank": 5}, {"rank": 6}, {"rank": None}]

    assert recall_at_k(rows, 5) == 0.5


def test_recall_at_k_empty_is_zero() -> None:
    assert recall_at_k([], 5) == 0.0


def test_markdown_reports_recall_and_dedupe_flag() -> None:
    rows = [
        {"id": "q1", "query": "x", "rank": 1, "sources": ["a.md"],
         "keyword_hit": True, "top1_score": 0.7},
        {"id": "q2", "query": "y", "rank": None, "sources": ["b.md"],
         "keyword_hit": False, "top1_score": 0.3},
    ]

    report = to_markdown(rows, top_k=5, dedupe=True, model="fake")

    assert "Recall@5：50%" in report
    assert "文档去重：开" in report
    assert "未命中" in report
