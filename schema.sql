-- Extensions (pg_textsearch must be enabled in the Selfhost.dev console first,
-- and the restart must have finished, or the second line will fail)
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_textsearch;

DROP TABLE IF EXISTS docs;

CREATE TABLE docs (
    id      text PRIMARY KEY,
    title   text,
    body    text,
    -- title + abstract, built exactly like the text that was embedded
    content text NOT NULL,
    tsv     tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    emb     vector(384)
);

-- No indexes here: they are built after loading so each build can be timed.
-- See `python bench.py index`.