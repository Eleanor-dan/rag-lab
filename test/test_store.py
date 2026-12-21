from __future__ import annotations

from rag_lab.store import InMemoryStore
from rag_lab.types import Chunk


def make_chunk(text: str, source: str = "a.md", ord_: int = 0) -> Chunk:
    return Chunk(content=text, source=source, heading="h", ord=ord_, content_hash=f"{source}-{ord_}")


def test_upsert_is_idempotent() -> None:
    store = InMemoryStore()
    chunk = make_chunk("hello")

    assert store.upsert([chunk], [[1.0, 0.0]]) == 1
    assert store.upsert([chunk], [[1.0, 0.0]]) == 0
    assert store.count() == 1


def test_search_orders_by_similarity() -> None:
    store = InMemoryStore()
    store.upsert(
        [make_chunk("a", ord_=0), make_chunk("b", ord_=1)],
        [[1.0, 0.0], [0.0, 1.0]],
    )

    hits = store.search([0.9, 0.1], top_k=2)

    assert hits[0].chunk.content == "a"
    assert hits[0].score > hits[1].score


def test_search_filters_by_source_prefix() -> None:
    store = InMemoryStore()
    store.upsert(
        [make_chunk("a", source="ops/a.md", ord_=0), make_chunk("b", source="dev/b.md", ord_=1)],
        [[1.0, 0.0], [1.0, 0.0]],
    )

    hits = store.search([1.0, 0.0], top_k=5, source_prefix="ops/")

    assert [hit.chunk.source for hit in hits] == ["ops/a.md"]


def test_search_handles_zero_vector() -> None:
    store = InMemoryStore()
    store.upsert([make_chunk("a")], [[0.0, 0.0]])

    hits = store.search([1.0, 0.0])

    assert hits[0].score == 0.0

def test_all_chunks_is_stable_and_ordered() -> None:
    store = InMemoryStore()
    store.upsert(
        [Chunk(content="b", source="b.md", content_hash="1"),
         Chunk(content="a", source="a.md", content_hash="2")],
        [[1.0], [1.0]],
    )

    chunks = store.all_chunks()
    assert [c.source for c in chunks] == ["b.md", "a.md"]   # 插入顺序
