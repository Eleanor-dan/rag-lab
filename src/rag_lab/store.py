from __future__ import annotations

import math
from typing import Any
from .types import Chunk, SearchHit

_DDL = """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id          bigserial PRIMARY KEY,
    source      text UNIQUE NOT NULL,
    title       text NOT NULL DEFAULT '',
    ingested_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
    id           bigserial PRIMARY KEY,
    source       text NOT NULL,
    heading      text NOT NULL DEFAULT '',
    ord          integer NOT NULL,
    content      text NOT NULL,
    content_hash text UNIQUE NOT NULL,
    parent_id    text,
    char_start   integer NOT NULL DEFAULT 0,
    char_end     integer NOT NULL DEFAULT 0,
    embedding    vector({dim}) NOT NULL
);

CREATE INDEX IF NOT EXISTS chunks_source_idx ON chunks (source);
"""

def _cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a*b for a, b in zip(left, right, strict=False))
    norm = math.sqrt(sum(a * a for a in left)) * math.sqrt(sum(b * b for b in right))
    return dot/norm if norm else 0.0

def _vector_literal(vector: list[float]) -> str:
    return "[" + ",".join(f"{value:.6f}" for value in vector) + "]"

class InMemoryStore:
    def __init__(self):
        self._items: list[tuple[Chunk, list[float]]] = []

    def count(self) -> int:
        return len(self._items)

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> int:
        existing = {chunk.content_hash for chunk, _ in self._items}
        added = 0
        for chunk, vector in zip(chunks, vectors):
            if chunk.content_hash in existing:
                continue
            self._items.append((chunk, vector))
            existing.add(chunk.content_hash)
            added += 1
        return added

    def search(self, vector: list[float], top_k: int = 5, source_prefix: str | None = None) -> list[SearchHit]:
        hits: list[SearchHit] = []
        for chunk, stored in self._items:
            if source_prefix and not chunk.source.startswith(source_prefix):
                continue
            hits.append(SearchHit(chunk=chunk, score=_cosine(vector, stored)))
        hits.sort(key=lambda hit: hit.score, reverse=True)
        return hits[: top_k]

    def all_chunks(self, limit: int = 200000) -> list[Chunk]:
        return [chunk for chunk, _  in self._items][: limit]

class PgVectorStore:
    def __init__(self, dsn: str, dim: int = 1024) -> None:
        self.dsn = dsn
        self.dim = dim

    def connect(self) -> Any:
        import psycopg
        return psycopg.connect(self.dsn)

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.execute(_DDL.format(dim = self.dim))
            conn.commit()

    def check_dim(self) -> int:
        sql = """
            SELECT atttypmod FROM pg_attribute
            WHERE attrelid = to_regclass('chunks') AND attname = 'embedding'
        """
        with self.connect() as conn:
            row = conn.execute(sql).fetchone()
        return int(row[0]) if row else -1

    def count(self) -> int:
        with self.connect() as conn:
            row = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()
        return int(row[0]) if row else 0

    def check_dimensions(self, vectors: list[list[float]], dim: int) -> None:
        for index, vector in enumerate(vectors):
            if len(vector) != dim:
                raise ValueError(
                    f"vector {index} has {len(vector)} dims, expected {dim}; "
                "换 embedding 模型后必须重建表并重灌数据"
                )

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> int:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")

        self.check_dimensions(vectors, self.dim)

        rows = [
            (
                chunk.source,
                chunk.heading,
                chunk.ord,
                chunk.content,
                chunk.content_hash,
                chunk.parent_id,
                chunk.char_start,
                chunk.char_end,
                _vector_literal(vector)
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]

        with self.connect() as conn:
            with conn.cursor() as cur:
                for source in {chunk.source for chunk in chunks}:
                    cur.execute(
                        """
                        INSERT INTO documents (source) VALUES(%s)
                        ON CONFLICT(source) DO UPDATE SET ingested_at = now()
                        """,
                        (source,),
                    )
                cur.executemany(
                    """
                    INSERT INTO chunks
                        (source, heading, ord, content, content_hash, parent_id,
                         char_start, char_end, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
                    ON CONFLICT(content_hash) DO NOTHING
                    """,
                    rows,
                )
                added = cur.rowcount
            conn.commit()
        return int(added) or 0

    def search(
            self,
            vector: list[float],
            top_k: int = 5,
            source_prefix: str| None = None,
    ) -> list[SearchHit]:
        literal = _vector_literal(vector)
        where = ""
        params: list[Any] = [literal]

        if source_prefix:
            where = "WHERE source LIKE %s"
            params.append(f"{source_prefix}%")
        params.extend([literal, top_k])

        sql = f"""
            SELECT source, heading, ord, content, content_hash, parent_id,
                   char_start, char_end,
                   1 - (embedding <=> %s::vector) AS score
            FROM chunks
            {where}
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """
        with self.connect() as conn:
            rows = conn.execute(sql, params).fetchall()

        return [
            SearchHit(
                chunk=Chunk(
                    content=row[3],
                    source=row[0],
                    heading=row[1],
                    ord=row[2],
                    content_hash=row[4],
                    parent_id=row[5],
                    char_start=row[6],
                    char_end=row[7],
                ),
                score=float(row[8]),
            )
            for row in rows
        ]

    def all_chunks(self, limit: int = 200000) -> list[Chunk]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT source, heading, ord, content, content_hash, parent_id,
                        char_start, char_end
                from chunks
                ORDER BY source, ord
                LIMIT %s
                """,
                (limit,),
            ).fetchall()

        return [
            Chunk(
                content=row[3], source=row[0], heading=row[1], ord=row[2],
                content_hash=row[4], parent_id=row[5],
                char_start=row[6], char_end=row[7],
            )
            for row in rows
        ]



    

        


