"""
Hybrid search benchmark on Postgres (BM25 + pgvector) using BEIR SciFact.

Usage:
    python bench.py download
"""
import argparse
import json
import math
import os
import platform
import re
import subprocess
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import requests
from dotenv import load_dotenv
from tqdm import tqdm

DATA_DIR = Path("data")
DATASET_NAME = "scifact"
# Check this against the BEIR datasets page before relying on it.
DATASET_URL = (
    "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip"
)
MODEL_NAME = "all-MiniLM-L6-v2"
INDEX_NAMES = {
    "gin": "docs_tsv_gin",
    "bm25": "docs_content_bm25",
    "hnsw": "docs_emb_hnsw",
}

INDEX_SQL = {
    "gin": "CREATE INDEX docs_tsv_gin ON docs USING gin (tsv)",
    "bm25": (
        "CREATE INDEX docs_content_bm25 ON docs "
        "USING bm25 (content) WITH (text_config = 'english')"
    ),
    "hnsw": (
        "CREATE INDEX docs_emb_hnsw ON docs "
        "USING hnsw (emb vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    ),
}

# One SQL per single-method search. LIMIT %(n)s is the candidate count.
SEARCH_SQL = {
    "ts": (
        "WITH q AS (SELECT replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery AS tq) "
        "SELECT id FROM docs, q WHERE tsv @@ q.tq "
        "ORDER BY ts_rank_cd(tsv, q.tq) DESC, id LIMIT %(n)s"
    ),
    "bm25": (
        f"SELECT id FROM docs "
        f"ORDER BY content <@> to_bm25query(%(q)s, '{INDEX_NAMES['bm25']}') LIMIT %(n)s"
    ),
    "vec": "SELECT id FROM docs ORDER BY emb <=> %(emb)s LIMIT %(n)s",
}
SEARCH_INDEX = {"ts": "gin", "bm25": "bm25", "vec": "hnsw"}

METHOD_LABELS = {
    "ts": "1 Keyword, built-in (ts_rank_cd)",
    "bm25": "2 Keyword, BM25 (pg_textsearch)",
    "vec": "3 Vector (pgvector HNSW)",
    "hybrid_ts": "4 Hybrid A (built-in + vector, RRF)",
    "hybrid_bm25": "5 Hybrid B (BM25 + vector, RRF)",
}


def count_lines(path: Path) -> int:
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def load_test_qrels(path: Path) -> dict[str, dict[str, int]]:
    """qrels/test.tsv columns: query-id, corpus-id, score (first row is a header)."""
    qrels: dict[str, dict[str, int]] = {}
    with path.open("r", encoding="utf-8") as f:
        next(f)  # skip header
        for line in f:
            line = line.strip()
            if not line:
                continue
            qid, did, score = line.split("\t")
            qrels.setdefault(qid, {})[did] = int(score)
    return qrels


def download() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    target_dir = DATA_DIR / DATASET_NAME

    if (target_dir / "corpus.jsonl").exists():
        print(f"{target_dir} already exists, skipping download.")
    else:
        zip_path = DATA_DIR / f"{DATASET_NAME}.zip"
        print(f"Downloading {DATASET_URL}")
        with requests.get(DATASET_URL, stream=True, timeout=60) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            with zip_path.open("wb") as f, tqdm(
                total=total, unit="B", unit_scale=True, desc=zip_path.name
            ) as bar:
                for chunk in r.iter_content(chunk_size=1024 * 64):
                    f.write(chunk)
                    bar.update(len(chunk))

        print("Unzipping...")
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(DATA_DIR)
        zip_path.unlink()

    corpus_path = target_dir / "corpus.jsonl"
    queries_path = target_dir / "queries.jsonl"
    qrels_path = target_dir / "qrels" / "test.tsv"

    for p in (corpus_path, queries_path, qrels_path):
        if not p.exists():
            raise SystemExit(f"Missing expected file: {p}")

    qrels = load_test_qrels(qrels_path)
    n_judgements = sum(len(v) for v in qrels.values())

    print()
    print(f"documents in corpus.jsonl : {count_lines(corpus_path)}")
    print(f"queries in queries.jsonl  : {count_lines(queries_path)}")
    print(f"test queries in qrels     : {len(qrels)}")
    print(f"test qrels rows           : {n_judgements}")


def get_cpu_name() -> str:
    """Real CPU name on Windows via PowerShell; falls back to platform info."""
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Processor).Name"],
            capture_output=True, text=True, timeout=20,
        )
        name = out.stdout.strip()
        if name:
            return name
    except Exception:
        pass
    return platform.processor() or "unknown"


def embed() -> None:
    from sentence_transformers import SentenceTransformer

    target_dir = DATA_DIR / DATASET_NAME
    qrels = load_test_qrels(target_dir / "qrels" / "test.tsv")

    # documents: title + abstract, ids kept as strings, same order as embeddings
    doc_ids, doc_texts = [], []
    with (target_dir / "corpus.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            title = (row.get("title") or "").strip()
            text = (row.get("text") or "").strip()
            doc_ids.append(row["_id"])
            doc_texts.append(f"{title}. {text}" if title else text)

    # queries: only the ones listed in the test qrels
    query_ids, query_texts = [], []
    with (target_dir / "queries.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            if row["_id"] in qrels:
                query_ids.append(row["_id"])
                query_texts.append(row["text"])

    assert len(query_ids) == len(qrels), "some test queries are missing from queries.jsonl"
    print(f"documents: {len(doc_ids)}  test queries: {len(query_ids)}")

    cpu = get_cpu_name()
    print(f"CPU: {cpu}")
    print(f"Loading {MODEL_NAME} (first run downloads it)...")
    model = SentenceTransformer(MODEL_NAME, device="cpu")
    max_seq = model.max_seq_length

    t0 = time.perf_counter()
    doc_emb = model.encode(
        doc_texts, batch_size=64, normalize_embeddings=True,
        show_progress_bar=True, convert_to_numpy=True,
    ).astype(np.float32)
    doc_seconds = time.perf_counter() - t0

    t0 = time.perf_counter()
    query_emb = model.encode(
        query_texts, batch_size=64, normalize_embeddings=True,
        show_progress_bar=True, convert_to_numpy=True,
    ).astype(np.float32)
    query_seconds = time.perf_counter() - t0

    np.save(DATA_DIR / "doc_embeddings.npy", doc_emb)
    np.save(DATA_DIR / "query_embeddings.npy", query_emb)
    (DATA_DIR / "doc_ids.json").write_text(json.dumps(doc_ids), encoding="utf-8")
    (DATA_DIR / "query_ids.json").write_text(json.dumps(query_ids), encoding="utf-8")

    info = {
        "model": MODEL_NAME,
        "max_seq_length": max_seq,
        "normalized": True,
        "cpu": cpu,
        "device": "cpu",
        "doc_count": len(doc_ids),
        "query_count": len(query_ids),
        "doc_embedding_seconds": round(doc_seconds, 1),
        "query_embedding_seconds": round(query_seconds, 1),
    }
    Path("results").mkdir(exist_ok=True)
    Path("results/embed_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")

    print()
    print(f"doc embeddings   : {doc_emb.shape}  mean norm {np.linalg.norm(doc_emb, axis=1).mean():.4f}")
    print(f"query embeddings : {query_emb.shape}  mean norm {np.linalg.norm(query_emb, axis=1).mean():.4f}")
    print(f"max_seq_length   : {max_seq}")
    print(f"doc embedding time   : {doc_seconds:.1f}s")
    print(f"query embedding time : {query_seconds:.1f}s")
    print("saved to data/ and results/embed_info.json")

def ndcg_at_k(ranked: list[str], relevant: dict[str, int], k: int = 10) -> float:
    """Binary-gain nDCG@k for one query. ranked is best-first."""
    dcg = sum(
        1.0 / math.log2(i + 2)
        for i, doc in enumerate(ranked[:k])
        if relevant.get(doc, 0) > 0
    )
    n_rel = sum(1 for s in relevant.values() if s > 0)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(min(n_rel, k)))
    return dcg / idcg if idcg > 0 else 0.0


def recall_at_k(ranked: list[str], relevant: dict[str, int], k: int = 10) -> float:
    """Share of this query's correct docs that appear in the top k."""
    rel_docs = {d for d, s in relevant.items() if s > 0}
    if not rel_docs:
        return 0.0
    return len(rel_docs & set(ranked[:k])) / len(rel_docs)


def evaluate(run: dict[str, list[str]], qrels: dict[str, dict[str, int]], k: int = 10):
    """
    Score one method. Every qrels query counts, so a query missing from the run
    scores 0 and all methods are averaged over the same 300 questions.
    Returns (summary, per_query).
    """
    per_query = {}
    for qid, relevant in qrels.items():
        ranked = run.get(qid, [])
        per_query[qid] = {
            "ndcg": ndcg_at_k(ranked, relevant, k),
            "recall": recall_at_k(ranked, relevant, k),
        }
    n = len(per_query)
    summary = {
        f"ndcg@{k}": sum(v["ndcg"] for v in per_query.values()) / n,
        f"recall@{k}": sum(v["recall"] for v in per_query.values()) / n,
        "queries": n,
    }
    return summary, per_query


def rrf(list_a: list[str], list_b: list[str], k: int = 60, n: int = 40) -> list[str]:
    """
    Reciprocal Rank Fusion of two best-first lists.
    Uses the first n candidates of each list, 1-based ranks, score = sum 1/(k+rank).
    Ties are broken by doc id so results are deterministic.
    """
    scores: dict[str, float] = {}
    for lst in (list_a, list_b):
        for rank, doc in enumerate(lst[:n], start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda d: (-scores[d], d))


def selftest() -> None:
    qrels = load_test_qrels(DATA_DIR / DATASET_NAME / "qrels" / "test.tsv")

    # 1. perfect run: correct docs first -> 1.0 on both metrics
    perfect = {q: list(rel.keys()) for q, rel in qrels.items()}
    s, _ = evaluate(perfect, qrels)
    assert math.isclose(s["ndcg@10"], 1.0) and math.isclose(s["recall@10"], 1.0), s
    print("perfect run      :", s)

    # 2. unrelated doc ids -> 0.0
    wrong = {q: [f"nope{i}" for i in range(10)] for q in qrels}
    s, _ = evaluate(wrong, qrels)
    assert s["ndcg@10"] == 0.0 and s["recall@10"] == 0.0, s
    print("unrelated run    :", s)

    # 3. missing queries score 0, not skipped
    s, _ = evaluate({}, qrels)
    assert s["ndcg@10"] == 0.0 and s["queries"] == len(qrels), s
    print("empty run        :", s)

    # 4. hand-checked: one correct doc at rank 3 -> nDCG 1/log2(4) = 0.5, recall 1.0
    r = {"q": {"d": 1}}
    s, _ = evaluate({"q": ["x", "y", "d"]}, r)
    assert math.isclose(s["ndcg@10"], 0.5) and math.isclose(s["recall@10"], 1.0), s
    print("rank-3 case      :", s)

    # 5. correct doc at rank 11 -> outside the top 10 -> 0.0
    s, _ = evaluate({"q": [f"x{i}" for i in range(10)] + ["d"]}, r)
    assert s["ndcg@10"] == 0.0 and s["recall@10"] == 0.0, s
    print("rank-11 case     :", s)

    # 6. hand-checked RRF, k=60: A=1/61, B=1/62+1/61, C=1/63+1/62, D=1/63
    fused = rrf(["A", "B", "C"], ["B", "C", "D"], k=60, n=3)
    assert fused == ["B", "C", "A", "D"], fused
    print("rrf order        :", fused)

    # 7. n truncates each list before fusing
    fused = rrf(["A", "B", "C"], ["D", "E", "F"], k=60, n=1)
    assert fused == ["A", "D"], fused
    print("rrf n=1          :", fused)

    print("\nall selftests passed")

def vector_local() -> None:
    """Exact brute-force cosine search in numpy. Dev sanity check, NOT a Postgres method."""
    target_dir = DATA_DIR / DATASET_NAME
    qrels = load_test_qrels(target_dir / "qrels" / "test.tsv")

    doc_emb = np.load(DATA_DIR / "doc_embeddings.npy")
    query_emb = np.load(DATA_DIR / "query_embeddings.npy")
    doc_ids = json.loads((DATA_DIR / "doc_ids.json").read_text(encoding="utf-8"))
    query_ids = json.loads((DATA_DIR / "query_ids.json").read_text(encoding="utf-8"))

    assert doc_emb.shape[0] == len(doc_ids), "doc embeddings and ids are misaligned"
    assert query_emb.shape[0] == len(query_ids), "query embeddings and ids are misaligned"

    # vectors are normalized, so dot product == cosine similarity
    t0 = time.perf_counter()
    scores = query_emb @ doc_emb.T  # (300, 5183)
    top = np.argsort(-scores, axis=1)[:, :10]
    elapsed = time.perf_counter() - t0

    run = {
        qid: [doc_ids[j] for j in top[i]]
        for i, qid in enumerate(query_ids)
    }
    summary, _ = evaluate(run, qrels)

    print("exact cosine (numpy, not Postgres)")
    print(f"  nDCG@10   : {summary['ndcg@10']:.4f}")
    print(f"  recall@10 : {summary['recall@10']:.4f}")
    print(f"  queries   : {summary['queries']}")
    print(f"  search time for all 300 queries: {elapsed:.3f}s")

    Path("results").mkdir(exist_ok=True)
    out = {
        "method": "exact cosine, numpy, not run in Postgres",
        "ndcg@10": round(summary["ndcg@10"], 4),
        "recall@10": round(summary["recall@10"], 4),
        "queries": summary["queries"],
    }
    Path("results/vector_local.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

def get_conn():
    """Connect using DATABASE_URL from .env. The URL is never printed."""
    import psycopg

    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")
    return psycopg.connect(url)


def load() -> None:
    from pgvector.psycopg import register_vector

    target_dir = DATA_DIR / DATASET_NAME
    doc_emb = np.load(DATA_DIR / "doc_embeddings.npy")
    doc_ids = json.loads((DATA_DIR / "doc_ids.json").read_text(encoding="utf-8"))
    assert doc_emb.shape[0] == len(doc_ids), "doc embeddings and ids are misaligned"

    rows = {}
    with (target_dir / "corpus.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            title = (row.get("title") or "").strip()
            body = (row.get("text") or "").strip()
            content = f"{title}. {body}" if title else body  # same as embed()
            rows[row["_id"]] = (title, body, content)

    assert set(rows) == set(doc_ids), "corpus ids and saved doc ids differ"

    with get_conn() as conn:
        conn.execute((Path("schema.sql")).read_text(encoding="utf-8"))
        conn.commit()
        register_vector(conn)  # the vector type exists only after schema.sql ran

        t0 = time.perf_counter()
        with conn.cursor() as cur:
            with cur.copy(
                "COPY docs (id, title, body, content, emb) FROM STDIN WITH (FORMAT BINARY)"
            ) as copy:
                copy.set_types(["text", "text", "text", "text", "vector"])
                for i, did in enumerate(tqdm(doc_ids, desc="loading")):
                    title, body, content = rows[did]
                    copy.write_row((did, title, body, content, doc_emb[i]))
        conn.commit()
        load_seconds = time.perf_counter() - t0

        conn.execute("ANALYZE docs")
        conn.commit()
        count = conn.execute("SELECT count(*) FROM docs").fetchone()[0]

    print(f"rows in docs: {count}  (expected {len(doc_ids)})")
    print(f"load time: {load_seconds:.1f}s")


def build_indexes() -> None:
    info = {}
    with get_conn() as conn:
        conn.autocommit = True
        conn.execute("SET max_parallel_maintenance_workers = 0")
        conn.execute("SET maintenance_work_mem = '64MB'")

        for name in INDEX_NAMES.values():
            conn.execute(f"DROP INDEX IF EXISTS {name}")

        info["versions"] = {
            "postgres": conn.execute("SELECT version()").fetchone()[0],
            "extensions": {
                n: v for n, v in conn.execute(
                    "SELECT extname, extversion FROM pg_extension"
                ).fetchall()
            },
        }
        info["settings"] = {
            s: conn.execute(f"SHOW {s}").fetchone()[0]
            for s in ("shared_buffers", "maintenance_work_mem","max_parallel_maintenance_workers", "max_connections")
        }
        info["rows"] = conn.execute("SELECT count(*) FROM docs").fetchone()[0]
        info["indexes"] = {}

        for key, sql in INDEX_SQL.items():
            t0 = time.perf_counter()
            conn.execute(sql)
            seconds = time.perf_counter() - t0
            size = conn.execute(
                "SELECT pg_relation_size(%s)", (INDEX_NAMES[key],)
            ).fetchone()[0]
            info["indexes"][key] = {
                "name": INDEX_NAMES[key],
                "sql": sql,
                "build_seconds": round(seconds, 2),
                "size_bytes": size,
            }
            print(f"{key:5s} build {seconds:7.2f}s  size {size / 1024 / 1024:8.2f} MB")

        conn.execute("ANALYZE docs")
        info["table_bytes"] = conn.execute(
            "SELECT pg_table_size('docs')"
        ).fetchone()[0]
        info["database_bytes"] = conn.execute(
            "SELECT pg_database_size(current_database())"
        ).fetchone()[0]

    print(f"table size    : {info['table_bytes'] / 1024 / 1024:.2f} MB")
    print(f"database size : {info['database_bytes'] / 1024 / 1024:.2f} MB")

    Path("results").mkdir(exist_ok=True)
    Path("results/index_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print("saved results/index_info.json")

def get_vector_conn():
    from pgvector.psycopg import register_vector

    conn = get_conn()
    register_vector(conn)
    return conn


def check() -> None:
    """The first-check queries from the brief. Safe to paste in the thread."""
    with get_conn() as conn:
        for sql in (
            "SELECT extname, extversion FROM pg_extension ORDER BY extname",
            "SHOW shared_buffers",
            "SHOW max_connections",
            "SELECT version()",
        ):
            print(">", sql)
            for row in conn.execute(sql).fetchall():
                print("  ", row)


def load_test_queries():
    """Returns ([(query_id, text, embedding)], qrels) for the 300 test questions."""
    target_dir = DATA_DIR / DATASET_NAME
    qrels = load_test_qrels(target_dir / "qrels" / "test.tsv")
    texts = {}
    with (target_dir / "queries.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                if row["_id"] in qrels:
                    texts[row["_id"]] = row["text"]
    query_ids = json.loads((DATA_DIR / "query_ids.json").read_text(encoding="utf-8"))
    emb = np.load(DATA_DIR / "query_embeddings.npy")
    queries = [(qid, texts[qid], emb[i]) for i, qid in enumerate(query_ids)]
    return queries, qrels


def search_params(method: str, text: str, emb, n: int) -> dict:
    return {"emb": emb, "n": n} if method == "vec" else {"q": text, "n": n}


def fetch_candidates(conn, queries, n: int):
    """Top-n doc ids per query for the 3 single methods, plus per-query ms."""
    conn.execute(f"SET hnsw.ef_search = {max(40, n)}")
    cands = {m: {} for m in SEARCH_SQL}
    times = {m: [] for m in SEARCH_SQL}
    for qid, text, emb in tqdm(queries, desc=f"searching (n={n})"):
        for m, sql in SEARCH_SQL.items():
            t0 = time.perf_counter()
            rows = conn.execute(sql, search_params(m, text, emb, n)).fetchall()
            times[m].append((time.perf_counter() - t0) * 1000)
            cands[m][qid] = [r[0] for r in rows]
    return cands, times


def fuse(cands, keyword_method: str, k: int, n: int) -> dict:
    """RRF of a keyword method and the vector method, top 10 per query."""
    return {
        qid: rrf(cands[keyword_method][qid], cands["vec"][qid], k=k, n=n)[:10]
        for qid in cands["vec"]
    }


def search_all() -> None:
    n, k = 40, 60  # first run: 40 candidates from each side, RRF k = 60
    queries, qrels = load_test_queries()

    with get_vector_conn() as conn:
        ef = max(40, n)
        cands, times = fetch_candidates(conn, queries, n)

    runs = {
        "ts": {q: v[:10] for q, v in cands["ts"].items()},
        "bm25": {q: v[:10] for q, v in cands["bm25"].items()},
        "vec": {q: v[:10] for q, v in cands["vec"].items()},
        "hybrid_ts": fuse(cands, "ts", k, n),
        "hybrid_bm25": fuse(cands, "bm25", k, n),
    }

    summaries, per_query = {}, {}
    print(f"\n{'method':40s} {'nDCG@10':>9s} {'recall@10':>10s}")
    for m, run in runs.items():
        s, pq = evaluate(run, qrels)
        summaries[m], per_query[m] = s, pq
        print(f"{METHOD_LABELS[m]:40s} {s['ndcg@10']:9.4f} {s['recall@10']:10.4f}")

    out = {
        "date": time.strftime("%Y-%m-%d"),
        "queries": len(queries),
        "rrf_k": k,
        "candidates": n,
        "hnsw_ef_search": ef,
        "summary": {m: {kk: round(vv, 4) if isinstance(vv, float) else vv
                        for kk, vv in s.items()} for m, s in summaries.items()},
        "per_query": per_query,
        "runs": runs,
    }
    Path("results").mkdir(exist_ok=True)
    Path("results/results.json").write_text(json.dumps(out), encoding="utf-8")
    print("\nsaved results/results.json")


def explain() -> None:
    """EXPLAIN (ANALYZE, BUFFERS) for methods 1-3 on the first test query."""
    queries, _ = load_test_queries()
    qid, text, emb = queries[0]
    Path("results").mkdir(exist_ok=True)

    with get_vector_conn() as conn:
        conn.execute("SET hnsw.ef_search = 40")
        for m, sql in SEARCH_SQL.items():
            rows = conn.execute(
                "EXPLAIN (ANALYZE, BUFFERS) " + sql, search_params(m, text, emb, 40)
            ).fetchall()
            plan = "\n".join(r[0] for r in rows)
            plan = re.sub(r"'\[[-+0-9eE.,]+\]'::vector", "'[...384 values omitted...]'::vector", plan)
            index_name = INDEX_NAMES[SEARCH_INDEX[m]]
            used = index_name in plan
            header = f"-- {METHOD_LABELS[m]} | query {qid} | index {index_name} used: {used}\n"
            Path(f"results/explain_{m}.txt").write_text(header + plan, encoding="utf-8")
            print(header + plan + "\n")

def sweep() -> None:
    """RRF sweep: change one setting at a time from the baseline (k=60, n=40)."""
    queries, qrels = load_test_queries()
    configs = [(60, 40), (20, 40), (100, 40), (60, 20), (60, 100)]  # (rrf k, candidates n)
    needed_n = sorted({n for _, n in configs})

    # one fetch per candidate count, so each case uses its own hnsw.ef_search
    cands_by_n, ef_by_n = {}, {}
    with get_vector_conn() as conn:
        for n in needed_n:
            cands_by_n[n], _ = fetch_candidates(conn, queries, n)
            ef_by_n[n] = max(40, n)

    rows = []
    print(f"\n{'k':>4s} {'n':>4s} | {'Hybrid A nDCG':>13s} {'recall':>7s} | {'Hybrid B nDCG':>13s} {'recall':>7s}")
    for k, n in configs:
        cands = cands_by_n[n]
        row = {"k": k, "n": n, "hnsw_ef_search": ef_by_n[n]}
        for name, keyword in (("hybrid_ts", "ts"), ("hybrid_bm25", "bm25")):
            s, _ = evaluate(fuse(cands, keyword, k, n), qrels)
            row[name] = {"ndcg@10": round(s["ndcg@10"], 4), "recall@10": round(s["recall@10"], 4)}
        rows.append(row)
        a, b = row["hybrid_ts"], row["hybrid_bm25"]
        print(f"{k:4d} {n:4d} | {a['ndcg@10']:13.4f} {a['recall@10']:7.4f} | {b['ndcg@10']:13.4f} {b['recall@10']:7.4f}")

    # single methods at each candidate count (scored on their top 10)
    singles = {}
    print(f"\nsingle methods by candidate count (top 10 scored)")
    print(f"{'n':>4s} {'ef':>4s} | " + " ".join(f"{m:>14s}" for m in SEARCH_SQL))
    for n in needed_n:
        singles[n] = {}
        for m in SEARCH_SQL:
            run = {q: v[:10] for q, v in cands_by_n[n][m].items()}
            s, _ = evaluate(run, qrels)
            singles[n][m] = {"ndcg@10": round(s["ndcg@10"], 4), "recall@10": round(s["recall@10"], 4)}
        print(f"{n:4d} {ef_by_n[n]:4d} | " + " ".join(f"{singles[n][m]['ndcg@10']:14.4f}" for m in SEARCH_SQL))

    out = {
        "date": time.strftime("%Y-%m-%d"),
        "queries": len(queries),
        "baseline": {"k": 60, "n": 40},
        "configs": rows,
        "single_methods_by_n": {str(n): v for n, v in singles.items()},
    }
    Path("results").mkdir(exist_ok=True)
    Path("results/sweep.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\nsaved results/sweep.json")

def percentiles(values: list[float]) -> dict:
    arr = np.array(values)
    return {
        "p50_ms": round(float(np.percentile(arr, 50)), 2),
        "p95_ms": round(float(np.percentile(arr, 95)), 2),
        "samples": len(values),
    }


def summarize(series: list[list[float]]) -> dict:
    """series = one list of per-query times (ms) per pass."""
    out = percentiles([v for run in series for v in run])
    out["per_pass"] = [percentiles(run) for run in series]
    return out


def explain_ms(conn, sql: str, params: dict) -> float:
    """Server-side execution time (ms) from EXPLAIN (ANALYZE, FORMAT JSON)."""
    rows = conn.execute("EXPLAIN (ANALYZE, FORMAT JSON) " + sql, params).fetchall()
    plan = rows[0][0]
    if isinstance(plan, str):
        plan = json.loads(plan)
    return float(plan[0]["Execution Time"])


def latency() -> None:
    n, k, passes = 40, 60, 3  # baseline settings: 40 candidates per side, RRF k = 60
    queries, _ = load_test_queries()

    rt = {m: [[] for _ in range(passes)] for m in METHOD_LABELS}   # round trip
    srv = {m: [[] for _ in range(passes)] for m in METHOD_LABELS}  # server side

    with get_vector_conn() as conn:
        conn.execute(f"SET hnsw.ef_search = {max(40, n)}")

        # warm-up: one untimed pass over every query and method
        for qid, text, emb in tqdm(queries, desc="warm-up"):
            for m, sql in SEARCH_SQL.items():
                conn.execute(sql, search_params(m, text, emb, n)).fetchall()

        # round trip: time execute + fetch from this laptop
        for p in range(passes):
            for qid, text, emb in tqdm(queries, desc=f"round trip, pass {p + 1}"):
                ids, t = {}, {}
                for m, sql in SEARCH_SQL.items():
                    t0 = time.perf_counter()
                    rows = conn.execute(sql, search_params(m, text, emb, n)).fetchall()
                    t[m] = (time.perf_counter() - t0) * 1000
                    ids[m] = [r[0] for r in rows]
                    rt[m][p].append(t[m])
                # hybrids: keyword search + vector search run one after the other, then fusion
                for h, kw in (("hybrid_ts", "ts"), ("hybrid_bm25", "bm25")):
                    t0 = time.perf_counter()
                    rrf(ids[kw], ids["vec"], k=k, n=n)[:10]
                    fuse_ms = (time.perf_counter() - t0) * 1000
                    rt[h][p].append(t[kw] + t["vec"] + fuse_ms)

        # server side: the database's own execution time, no network
        for p in range(passes):
            for qid, text, emb in tqdm(queries, desc=f"server side, pass {p + 1}"):
                s = {}
                for m, sql in SEARCH_SQL.items():
                    s[m] = explain_ms(conn, sql, search_params(m, text, emb, n))
                    srv[m][p].append(s[m])
                srv["hybrid_ts"][p].append(s["ts"] + s["vec"])        # fusion not included
                srv["hybrid_bm25"][p].append(s["bm25"] + s["vec"])

    result = {
        "date": time.strftime("%Y-%m-%d"),
        "queries": len(queries),
        "passes": passes,
        "candidates": n,
        "rrf_k": k,
        "hnsw_ef_search": max(40, n),
        "round_trip": {m: summarize(rt[m]) for m in METHOD_LABELS},
        "server_side": {m: summarize(srv[m]) for m in METHOD_LABELS},
    }
    Path("results").mkdir(exist_ok=True)
    Path("results/latency.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"\n{'method':40s} {'round trip p50/p95 (ms)':>25s} {'server p50/p95 (ms)':>22s}")
    for m in METHOD_LABELS:
        a, b = result["round_trip"][m], result["server_side"][m]
        print(f"{METHOD_LABELS[m]:40s} {a['p50_ms']:>11.2f} /{a['p95_ms']:>9.2f} "
              f"{b['p50_ms']:>11.2f} /{b['p95_ms']:>8.2f}")
    print("\nsaved results/latency.json")

def analysis(exact_ids: str | None = None) -> None:
    """Win/loss examples (hybrid vs vector) and the exact-term comparison. Offline."""
    sys.stdout.reconfigure(encoding="utf-8")  # titles can contain Greek letters etc.
    target_dir = DATA_DIR / DATASET_NAME
    res_path = Path("results/results.json")
    if not res_path.exists():
        raise SystemExit("results/results.json not found. Run: python bench.py search")
    res = json.loads(res_path.read_text(encoding="utf-8"))
    runs, per_q = res["runs"], res["per_query"]
    qrels = load_test_qrels(target_dir / "qrels" / "test.tsv")

    titles, doc_tokens = {}, {}
    with (target_dir / "corpus.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            titles[row["_id"]] = (row.get("title") or "").strip()
            text = f"{row.get('title') or ''} {row.get('text') or ''}".lower()
            doc_tokens[row["_id"]] = set(re.findall(r"[a-z0-9][a-z0-9\-]*", text))
    df = Counter(t for toks in doc_tokens.values() for t in toks)

    qtext = {}
    with (target_dir / "queries.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                if row["_id"] in qrels:
                    qtext[row["_id"]] = row["text"]

    def correct_docs(qid):
        return [d for d, s in qrels[qid].items() if s > 0]

    def ranks(method, qid):
        run = runs[method].get(qid, [])
        return ", ".join(str(run.index(d) + 1) if d in run else "-" for d in correct_docs(qid))

    def short(d, n=80):
        return f"{d}: {titles.get(d, '?')[:n]}"

    def example(qid, lines):
        lines.append(f"**Question {qid}:** {qtext[qid]}")
        lines.append("Correct answer: " + "; ".join(short(d) for d in correct_docs(qid)))
        for m, label in METHOD_LABELS.items():
            run = runs[m].get(qid, [])
            top3 = " | ".join(
                ("[correct] " if d in correct_docs(qid) else "") + titles.get(d, "?")[:50]
                for d in run[:3]
            )
            lines.append(
                f"- {label}: nDCG@10 {per_q[m][qid]['ndcg']:.3f}, "
                f"correct at rank {ranks(m, qid)} (- = not in top 10); top 3: {top3}"
            )
        lines.append("")

    lines = [
        f"# Analysis (run date {res['date']}, RRF k={res['rrf_k']}, {res['candidates']} candidates)",
        "",
        "The examples below are the largest differences in this run, not typical queries.",
        "",
    ]

    # ---- wins and losses: each hybrid against vector ----
    for h in ("hybrid_bm25", "hybrid_ts"):
        diffs = sorted(
            ((per_q[h][q]["ndcg"] - per_q["vec"][q]["ndcg"], q) for q in qrels),
            key=lambda x: (x[0], x[1]),
        )
        n_win = sum(1 for d, _ in diffs if d > 0)
        n_loss = sum(1 for d, _ in diffs if d < 0)
        n_tie = len(diffs) - n_win - n_loss
        lines += [
            f"## {METHOD_LABELS[h]} vs vector",
            f"Better on {n_win} queries, worse on {n_loss}, same nDCG@10 on {n_tie} (of {len(diffs)}).",
            "",
            "### 3 largest wins",
            "",
        ]
        for d, q in [x for x in reversed(diffs) if x[0] > 0][:3]:
            lines.append(f"nDCG@10 difference: +{d:.3f}")
            example(q, lines)
        lines += ["### 3 largest losses", ""]
        for d, q in [x for x in diffs if x[0] < 0][:3]:
            lines.append(f"nDCG@10 difference: {d:.3f}")
            example(q, lines)

    # ---- exact-term questions ----
    if exact_ids is None:
        def special(tok):  # looks like a gene, chemical or acronym
            return bool(re.search(r"\d", tok) or re.search(r"[A-Z]", tok[1:]) or "-" in tok)

        cands = []
        for qid in qrels:
            toks = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]+", qtext[qid])
            rare = [(t, df.get(t.lower(), 0)) for t in toks
                    if special(t) and 1 <= df.get(t.lower(), 0) <= 30]
            if rare:
                cands.append((min(c for _, c in rare), qid, rare))
        cands.sort(key=lambda x: (x[0], x[1]))
        print("\nCandidate exact-term questions (term, number of abstracts containing it):")
        print("The count is a whole-word match on lowercased text, not Postgres's stemmed index.\n")
        for _, qid, rare in cands[:40]:
            terms = ", ".join(f"{t} ({c})" for t, c in rare)
            print(f"{qid:>6s}  ts {per_q['ts'][qid]['ndcg']:.2f} bm25 {per_q['bm25'][qid]['ndcg']:.2f} "
                  f"vec {per_q['vec'][qid]['ndcg']:.2f} | {terms} | {qtext[qid][:90]}")
        print("\nPick 5 by reading them, then run:")
        print("  python bench.py analysis --exact ID1,ID2,ID3,ID4,ID5")
    else:
        chosen = [x.strip() for x in exact_ids.split(",") if x.strip()]
        for q in chosen:
            if q not in qrels:
                raise SystemExit(f"{q} is not one of the 300 test query ids")
        lines += [
            "## Exact-term questions: keyword vs vector",
            "",
            "| Question id | Question | ts nDCG | BM25 nDCG | vector nDCG | correct rank ts / BM25 / vector |",
            "|---|---|---|---|---|---|",
        ]
        for q in chosen:
            lines.append(
                f"| {q} | {qtext[q][:90]} | {per_q['ts'][q]['ndcg']:.3f} | {per_q['bm25'][q]['ndcg']:.3f} "
                f"| {per_q['vec'][q]['ndcg']:.3f} | {ranks('ts', q)} / {ranks('bm25', q)} / {ranks('vec', q)} |"
            )
        means = {m: sum(per_q[m][q]["ndcg"] for q in chosen) / len(chosen) for m in ("ts", "bm25", "vec")}
        lines += [
            "",
            f"Mean nDCG@10 over these {len(chosen)} questions: "
            f"ts {means['ts']:.3f}, BM25 {means['bm25']:.3f}, vector {means['vec']:.3f}",
            "",
        ]
        for q in chosen:
            example(q, lines)

    Path("results").mkdir(exist_ok=True)
    Path("results/analysis.md").write_text("\n".join(lines), encoding="utf-8")
    if exact_ids is not None:
        print("\n".join(lines))
    print("saved results/analysis.md")


def main() -> None:
    parser = argparse.ArgumentParser(description="Postgres hybrid search benchmark")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("download", help="download and unzip BEIR SciFact into data/")
    sub.add_parser("embed", help="embed docs and test queries with all-MiniLM-L6-v2")
    sub.add_parser("selftest", help="check the metric and RRF code on known cases")
    sub.add_parser("vector-local", help="exact numpy cosine search, a dev sanity check")
    sub.add_parser("check", help="print extension versions and server settings")
    sub.add_parser("load", help="create the schema and load docs + embeddings")
    sub.add_parser("index", help="build the 3 indexes (timed) and record sizes")
    sub.add_parser("explain", help="EXPLAIN ANALYZE for methods 1-3")
    sub.add_parser("search", help="run all 5 methods and score them")
    sub.add_parser("sweep", help="RRF k and candidate-count sweep")
    sub.add_parser("latency", help="p50/p95 latency, round trip and server side")
    p = sub.add_parser("analysis", help="win/loss examples and exact-term comparison (offline)")
    p.add_argument("--exact", help="comma-separated query ids for the exact-term comparison")

    args = parser.parse_args()
    commands = {
        "download": download,
        "embed": embed,
        "selftest": selftest,
        "vector-local": vector_local,
        "check": check,
        "load": load,
        "index": build_indexes,
        "explain": explain,
        "search": search_all,
        "sweep": sweep,
        "latency": latency,
    }
    if args.command == "analysis":
        analysis(args.exact)
    else:
        commands[args.command]()


if __name__ == "__main__":
    main()