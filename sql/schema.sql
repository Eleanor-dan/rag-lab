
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
    embedding    vector(1024) NOT NULL
);

CREATE INDEX IF NOT EXISTS chunks_source_idx ON chunks (source);