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
import subprocess
import time
import zipfile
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
            for s in ("shared_buffers", "maintenance_work_mem", "max_connections")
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



def main() -> None:
    parser = argparse.ArgumentParser(description="Postgres hybrid search benchmark")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("download", help="download and unzip BEIR SciFact into data/")
    sub.add_parser("embed", help="embed docs and test queries with all-MiniLM-L6-v2")
    sub.add_parser("selftest", help="check the metric and RRF code on known cases")
    sub.add_parser("vector-local", help="exact numpy cosine search, a dev sanity check")
    sub.add_parser("load", help="create the schema and load docs + embeddings")
    sub.add_parser("index", help="build the 3 indexes (timed) and record sizes")

    args = parser.parse_args()
    commands = {
        "download": download,
        "embed": embed,
        "selftest": selftest,
        "vector-local": vector_local,
        "load": load,
        "index": build_indexes,
    }
    commands[args.command]()


if __name__ == "__main__":
    main()