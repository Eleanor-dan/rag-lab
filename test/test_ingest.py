from __future__ import annotations

from pathlib import Path

from rag_lab.config import Settings
from rag_lab.embed import FakeEmbedder
from rag_lab.ingest import ingest
from rag_lab.store import InMemoryStore


def settings() -> Settings:
    return Settings(
        api_key="test",
        embed_dim=8,
        embed_batch=2,
        chunk_size=100,
        chunk_overlap=10,
        parent_size=300,
    )


def make_corpus(root: Path) -> None:
    (root / "a.md").write_text("# A\n\n" + "alpha " * 40, encoding="utf-8")
    (root / "b.md").write_text("# B\n\n" + "beta " * 40, encoding="utf-8")


def test_dry_run_does_not_embed_or_write(tmp_path: Path) -> None:
    make_corpus(tmp_path)
    store = InMemoryStore()

    stats = ingest(
        tmp_path,
        store=store,
        embedder=FakeEmbedder(8),
        settings=settings(),
        dry_run=True,
    )

    assert stats.documents == 2
    assert stats.chunks > 0
    assert store.count() == 0


def test_ingest_writes_chunks_and_is_idempotent(tmp_path: Path) -> None:
    make_corpus(tmp_path)
    store = InMemoryStore()
    cfg = settings()

    first = ingest(tmp_path, store=store, embedder=FakeEmbedder(8), settings=cfg)
    count_after_first = store.count()

    second = ingest(tmp_path, store=store, embedder=FakeEmbedder(8), settings=cfg)

    assert first.chunks == count_after_first
    assert first.failed == []
    assert second.chunks == first.chunks
    assert store.count() == count_after_first
