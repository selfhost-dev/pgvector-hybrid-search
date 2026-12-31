"""
Paired bootstrap on the per-question nDCG@10 scores in results/results.json.

Resamples the 300 test questions with replacement and reports a 95% range for
the difference between hybrid B (BM25 + pgvector) and each single method.
No database needed. Run: python bootstrap.py
"""

import json
from pathlib import Path

import numpy as np

RESULTS = Path(__file__).parent / "results" / "results.json"
RESAMPLES = 10_000
SEEDS = (0, 1, 2)  # three seeds, to show how much the range moves
HYBRID = "hybrid_bm25"
BASELINES = {"bm25": "BM25 alone", "vec": "pgvector alone"}


def main() -> None:
    per_query = json.loads(RESULTS.read_text(encoding="utf-8"))["per_query"]
    ids = sorted(per_query[HYBRID])

    for key, label in BASELINES.items():
        if sorted(per_query[key]) != ids:
            raise SystemExit(f"{key} and {HYBRID} cover different questions")
        # Paired: the difference is taken question by question.
        diff = np.array(
            [per_query[HYBRID][q]["ndcg"] - per_query[key][q]["ndcg"] for q in ids]
        )
        higher = int((diff > 1e-9).sum())
        lower = int((diff < -1e-9).sum())
        print(f"Hybrid B (BM25 + pgvector) minus {label}, {len(ids)} questions")
        print(f"  mean nDCG@10 difference: {diff.mean():+.4f}")
        print(f"  higher {higher}, lower {lower}, tied {len(ids) - higher - lower}")
        for seed in SEEDS:
            rng = np.random.default_rng(seed)
            picks = rng.integers(0, len(diff), size=(RESAMPLES, len(diff)))
            low, high = np.percentile(diff[picks].mean(axis=1), [2.5, 97.5])
            print(f"  seed {seed}: 95% range {low:+.4f} to {high:+.4f}")


if __name__ == "__main__":
    main()
