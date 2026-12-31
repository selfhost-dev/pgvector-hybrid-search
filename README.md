# Hybrid search on Postgres: BM25 + pgvector, scored against a dataset with known answers

Built by **Biswarup Mukherjee**. Full write-up: [pgvector Hybrid Search With BM25: Postgres Code and Results](https://selfhost.dev/blog/pgvector-hybrid-search/).

This repo answers one question: does hybrid search (keyword + vector) find better results than either one alone, and does BM25 beat Postgres's built-in keyword ranking? It runs the same 300 test questions through five methods on a Selfhost.dev Managed PostgreSQL database and scores each one against a file of known correct answers.

It is a small benchmark: one dataset, one script (`bench.py`), raw result files. It is not a product.

```mermaid
flowchart LR
    BEIR["BEIR SciFact<br/>zip download"] -->|"1 download"| Bench["Your laptop<br/>bench.py + all-MiniLM-L6-v2"]
    Bench -->|"2 load, index, query"| DB["Selfhost.dev<br/>Postgres 18, Mumbai"]
    DB -->|"3 ranked ids"| Bench
    Bench -->|"4 write"| Res["results/<br/>scores and timings"]
    Res -->|"5 git push"| GH["GitHub repo<br/>code and results"]
```

## Results

Scores on the 300 SciFact test questions (`results/results.json`). Both run from 0 to 1, and higher is better.

| Method | nDCG@10 | recall@10 |
|---|---|---|
| Hybrid B: BM25 + pgvector | **0.7107** | **0.8499** |
| BM25 (`pg_textsearch`) | 0.6893 | 0.8278 |
| Vector (`pgvector`) | 0.6417 | 0.7817 |
| Hybrid A: built-in keyword + pgvector | 0.5952 | 0.7529 |
| Built-in keyword (`ts_rank_cd`) | 0.3285 | 0.5006 |

`bootstrap.py` resamples the 300 questions 10,000 times to show how much the nDCG@10 differences could move:

| Difference in nDCG@10 | Mean | 95% range (about) |
|---|---|---|
| Hybrid B minus vector alone | +0.069 | +0.045 to +0.093 |
| Hybrid B minus BM25 alone | +0.021 | -0.003 to +0.046 |

The second range includes zero, so this test does not establish a clear improvement of hybrid B over BM25 alone.

## The dataset

BEIR SciFact: 5,183 scientific abstracts, 300 test questions, and `qrels/test.tsv`, which lists the correct abstract(s) for each test question (339 judgements in total). The file `queries.jsonl` also holds 809 train questions, which are ignored. Only the 300 questions listed in `qrels/test.tsv` are used.

The dataset and the embeddings are not stored in this repo. `bench.py` downloads and creates them (`data/` and `*.npy` are git-ignored).

## The five methods

```mermaid
flowchart LR
    Q["Question<br/>text and vector"] --> M1["1 Built-in keyword<br/>GIN, ts_rank_cd"]
    Q --> M3["3 Vector<br/>HNSW, cosine"]
    Q --> M2["2 BM25 keyword<br/>pg_textsearch index"]
    M1 --> HA["4 Hybrid A: RRF<br/>methods 1 and 3"]
    M3 --> HA
    M3 --> HB["5 Hybrid B: RRF<br/>methods 2 and 3"]
    M2 --> HB
```

| # | Method | How |
|---|---|---|
| 1 | Keyword, built-in | `tsvector` column + GIN index, ranked with `ts_rank_cd` |
| 2 | Keyword, BM25 | `pg_textsearch` extension: `USING bm25` index and the `<@>` operator |
| 3 | Vector | `pgvector` HNSW index, cosine distance |
| 4 | Hybrid A | methods 1 + 3 combined with Reciprocal Rank Fusion (RRF) |
| 5 | Hybrid B | methods 2 + 3 combined with RRF |

**Why hybrid.** Keyword search matches the words you typed, so it finds rare exact terms (a gene name, an identifier) but misses paraphrases. Vector search matches meaning, so it finds paraphrases but can miss exact terms. Hybrid search runs both and merges the two ranked lists.

**RRF.** Each document gets the sum of `1 / (k + rank)` over the lists it appears in (ranks start at 1). Documents are sorted by that sum, ties broken by document id. The script takes the first `n` candidates from each list ("candidates") and uses a constant `k`.

## Scoring

Every method goes through the same function, `evaluate()` in `bench.py`.

- **recall@10:** for each question, the share of its correct abstracts that appear in the top 10 results. Averaged over the questions.
- **nDCG@10:** like recall, but it rewards putting a correct abstract higher. A correct result at rank 1 counts 1, at rank 3 counts 0.5, and so on down to rank 10; the total is divided by the best possible total for that question. Averaged over the questions.
- A question where a method returns nothing correct scores 0. All methods are averaged over the same 300 questions.

`python bench.py selftest` checks this code on known cases before any database run.

## Repo layout

```
README.md          this file
bench.py           the whole benchmark: one script, one subcommand per step
bootstrap.py       95% ranges for the nDCG@10 differences (reads results/results.json)
schema.sql         extensions + the docs table (indexes are built later, timed)
requirements.txt   Python packages
.env.example       placeholder for DATABASE_URL
.gitignore         keeps .env, .venv, data/ and *.npy out of git
results/           output files written by the script
data/              downloaded dataset + embeddings (git-ignored, created by the script)
```

Files written to `results/`:

| File | Written by | Contents |
|---|---|---|
| `embed_info.json` | `embed` | model, max sequence length, CPU name, embedding times |
| `vector_local.json` | `vector-local` | exact numpy cosine search scores (a reference, not a Postgres method) |
| `index_info.json` | `index` | Postgres and extension versions, settings, per-index build time and size, table and database size |
| `explain_ts.txt`, `explain_bm25.txt`, `explain_vec.txt` | `explain` | `EXPLAIN (ANALYZE, BUFFERS)` plans for methods 1-3 on the first test question |
| `results.json` | `search` | scores for all five methods, per-question scores and returned ids |
| `sweep.json` | `sweep` | RRF k and candidate-count sweep |
| `latency.json` | `latency` | p50 / p95 latency per method, round trip and server side. The script always writes this name. |
| `latency_tls_off.json`, `latency_tls_on.json` | `latency`, renamed by hand | the same output from two separate runs, with TLS off and with TLS on. The repo keeps these two instead of `latency.json`. |
| `analysis.md` | `analysis` | largest wins and losses of each hybrid against vector, plus an exact-term comparison |

## The SQL

**Table** (`schema.sql`):

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_textsearch;

DROP TABLE IF EXISTS docs;
CREATE TABLE docs (
    id      text PRIMARY KEY,
    title   text,
    body    text,
    content text NOT NULL,   -- title + abstract, the same text that was embedded
    tsv     tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    emb     vector(384)
);
```

**Indexes** (built by `python bench.py index`, each timed):

```sql
CREATE INDEX docs_tsv_gin ON docs USING gin (tsv);

CREATE INDEX docs_content_bm25 ON docs
  USING bm25 (content) WITH (text_config = 'english');

CREATE INDEX docs_emb_hnsw ON docs
  USING hnsw (emb vector_cosine_ops) WITH (m = 16, ef_construction = 64);
```

**Queries** (`:n` is the candidate count, `:q` the question text, `:emb` the question embedding):

```sql
-- 1 Keyword, built-in. plainto_tsquery joins words with AND; the & is turned into |
--   so a question matches documents containing any of its terms (an OR query).
WITH q AS (
  SELECT replace(plainto_tsquery('english', :q)::text, '&', '|')::tsquery AS tq
)
SELECT id FROM docs, q
WHERE tsv @@ q.tq
ORDER BY ts_rank_cd(tsv, q.tq) DESC, id
LIMIT :n;

-- 2 Keyword, BM25 (scores are negative, so ascending order is best-first)
SELECT id FROM docs
ORDER BY content <@> to_bm25query(:q, 'docs_content_bm25')
LIMIT :n;

-- 3 Vector
SELECT id FROM docs
ORDER BY emb <=> :emb
LIMIT :n;
```

Methods 4 and 5 run query 1 or 2 plus query 3, then fuse the two id lists with RRF in Python (`rrf()` in `bench.py`) and keep the top 10.

## Choices that affect the numbers

- The OR rewrite in query 1 is a design decision, not a Postgres default. A different query form would give different results for methods 1 and 4.
- Vector search sets `hnsw.ef_search = max(40, n)`. The value used is recorded in `results.json`, `sweep.json` and `latency.json`.
- Embeddings are normalized, so cosine distance matches the HNSW operator class used.
- The model, all-MiniLM-L6-v2, truncates input at 256 tokens, so long abstracts are cut off.
- `index` sets `max_parallel_maintenance_workers = 0` and `maintenance_work_mem = '64MB'` for its own session. Both values are written to `index_info.json`.

## Requirements

- A Selfhost.dev Managed PostgreSQL 18 database with **pgvector** and **pg_textsearch** enabled. pg_textsearch runs on PostgreSQL 17 and 18 only.
- Network access to the database allowed from your machine (for example, specific IP ranges including your laptop's address).
- Python 3.12. An attempt on Python 3.10.0 failed to resolve the dependencies.
- Enough disk and RAM to embed about 5,000 abstracts with a small sentence-transformers model on CPU.
- Optional: TLS turned on in the database's Configuration page. If it is on, the connection string needs `?sslmode=require` (see Setup).

## Setup

Windows (PowerShell), using [uv](https://docs.astral.sh/uv/):

```powershell
uv venv --python 3.12
.venv\Scripts\Activate.ps1
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install "psycopg[binary]" pgvector sentence-transformers numpy python-dotenv requests tqdm
Copy-Item .env.example .env
```

macOS / Linux:

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install "psycopg[binary]" pgvector sentence-transformers numpy python-dotenv requests tqdm
cp .env.example .env
```

Then edit `.env` and put your own connection string in it:

```
DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DBNAME
```

**TLS.** If TLS is turned on for your database, plaintext connections are refused, so end the URL with `?sslmode=require`:

```
DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DBNAME?sslmode=require
```

If TLS is off, leave `sslmode` out, because `require` will fail. `sslmode=require` encrypts the connection but does not verify the server's certificate. `.env` is git-ignored. Never commit it, paste it in an issue or put it in a screenshot.

**Warning:** `python bench.py load` runs `schema.sql`, which does `DROP TABLE IF EXISTS docs`. Use a database that has no table you care about named `docs`.

## Run

Run these in order. Each step prints what it did, and the later ones write to `results/`.

```
python bench.py download     # fetch SciFact into data/ and print counts
python bench.py embed        # embed docs and the 300 test questions on CPU
python bench.py selftest     # check the metric and RRF code (no database needed)
python bench.py vector-local # optional: exact numpy cosine search, no database needed
python bench.py check        # extension versions and server settings
python bench.py load         # create the schema and bulk-load docs + embeddings
python bench.py index        # build the 3 indexes, timed, with sizes
python bench.py explain      # EXPLAIN (ANALYZE) for methods 1-3
python bench.py search       # score all 5 methods (RRF k=60, 40 candidates)
python bench.py sweep        # RRF k in {20, 60, 100}, candidates in {20, 40, 100}
python bench.py latency      # p50 / p95, round trip and server side
python bench.py analysis     # prints candidate exact-term questions
python bench.py analysis --exact ID1,ID2,ID3,ID4,ID5   # replace ID1..ID5 with real query ids
python bootstrap.py          # 95% ranges for the nDCG@10 differences, no database needed
```

Notes:

- `download` fetches SciFact from https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip
- `embed` downloads the model on first run. On Windows the CPU name is read through PowerShell; on other systems it falls back to `platform.processor()`, which can be vague, so note your CPU yourself.
- `latency` runs one query at a time on a single connection. It says nothing about concurrent load. Round-trip times include your network distance to the database.
- `latency` always writes `results/latency.json`. To compare TLS off and on, copy that file to a new name before each re-run, because the next run overwrites it.
- If you re-run `search`, re-run `analysis` afterwards, because `analysis` reads `results/results.json`.
- Run `analysis --exact ...` last. Running plain `analysis` afterwards overwrites `analysis.md` without the exact-term table. Replace `ID1,...,ID5` with five real query ids from the candidate list the first run prints, and don't paste the placeholders as they are.


## Scope

One dataset (SciFact) and one run per setting. A larger dataset (FiQA) was not measured.