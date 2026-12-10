from __future__ import annotations

import math

from rag_lab.embed import FakeEmbedder


def test_fake_embedder_is_deterministic() -> None:
    embedder = FakeEmbedder(dim=16)

    first = embedder.embed_batch(["hello"])
    second = embedder.embed_batch(["hello"])

    assert first == second
    assert len(first[0]) == 16


def test_fake_embedder_differs_by_text() -> None:
    embedder = FakeEmbedder(dim=16)

    a, b = embedder.embed_batch(["hello", "world"])

    assert a != b


def test_fake_embedder_is_normalized() -> None:
    embedder = FakeEmbedder(dim=32)

    vector = embedder.embed_batch(["normalize me"])[0]
    norm = math.sqrt(sum(value * value for value in vector))

    assert abs(norm - 1.0) < 1e-9
