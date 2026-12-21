from rag_lab.hybrid import tokenize
from rag_lab.hybrid import BM25Index, rrf_fuse
from rag_lab.types import Chunk


def test_tokenize_mixed() -> None:
    assert tokenize("KV Cache 缓存") == ["kv", "cache", "缓存"]


def test_tokenize_single_cjk() -> None:
    assert tokenize("热") == ["热"]


def test_tokenize_empty() -> None:
    assert tokenize("!!!") == []

def _chunks() -> list[Chunk]:
    return [
        Chunk(content="pgvector 维度报错 重建表", source="a.md", content_hash="1"),
        Chunk(content="pgvector 建表 扩展", source="b.md", content_hash="2"),
        Chunk(content="完全无关的内容", source="c.md", content_hash="3"),
    ]


def test_bm25_hits_exact_term() -> None:
    index = BM25Index(_chunks())
    hits = index.search("重建表", top_k=3)

    assert hits[0][0].source == "a.md"


def test_bm25_rare_term_beats_common_term() -> None:
    chunks = [
        Chunk(content="缓存 缓存 缓存 特殊词", source="a.md", content_hash="1"),
        Chunk(content="缓存 缓存 缓存 缓存", source="b.md", content_hash="2"),
    ]
    index = BM25Index(chunks)
    hits = index.search("特殊词", top_k=2)

    assert hits[0][0].source == "a.md"


def test_bm25_empty_query_returns_nothing() -> None:
    assert BM25Index(_chunks()).search("", top_k=3) == []

def test_rrf_prefers_document_ranked_high_by_both() -> None:
    # A: doc1 第 1，doc2 第 3；B: doc2 第 1，doc1 第 3
    fused = dict(rrf_fuse([["doc1", "x", "doc2"], ["doc2", "y", "doc1"]], k=60))

    assert fused["doc1"] == fused["doc2"]        # 对称，应该相等
    assert fused["doc1"] > fused["x"]


def test_rrf_empty() -> None:
    assert rrf_fuse([]) == []