from __future__ import annotations

import hashlib
from .types import Document

def fingerprint(text: str) -> str:
    normalized = "".join(text.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]

def find_duplicates(docs: list[Document]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for doc in docs:
        groups.setdefault(fingerprint(doc.text), []).append(doc.source)

    return {key: sources for key, sources in groups.items() if len(sources) > 1}


