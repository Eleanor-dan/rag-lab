from __future__ import annotations

import sys
from pathlib import Path
from rag_lab.chunking import chunk_document
from rag_lab.config import Settings
from rag_lab.corpus import find_duplicates
from rag_lab.loaders import load_path

def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else ("docs/corpus").resolve()
    settings = Settings()
    docs = load_path(root)

    print(f"{'source':44} {'chars':>7} {'chunks':>7}")

    total_chunks = 0
    for doc in docs:
        chunks = chunk_document(
            doc,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap,
            parent_size=settings.parent_size,
        )
        total_chunks += len(chunks)
        print(f"{doc.source:44} {len(doc.text):>7} {len(chunks):>7}")
    duplicates = find_duplicates(docs)
    if duplicates:
        print("\n重复文档： ")
        for sources in duplicates.values():
            print(" -", ",".join(sources))
    else:
        print("\n没有重复文档")

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
