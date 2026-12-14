from __future__ import annotations

from rag_lab.corpus import find_duplicates, fingerprint
from rag_lab.types import Document


def test_fingerprint_ignores_whitespace() -> None:
    assert fingerprint("hello  world\n") == fingerprint("helloworld")


def test_find_duplicates_groups_copies() -> None:
    docs = [
        Document(source="a.md", title="a", text="hello world"),
        Document(source="b.md", title="b", text="hello   world\n"),
        Document(source="c.md", title="c", text="different"),
    ]

    groups = find_duplicates(docs)

    assert len(groups) == 1
    assert sorted(next(iter(groups.values()))) == ["a.md", "b.md"]
