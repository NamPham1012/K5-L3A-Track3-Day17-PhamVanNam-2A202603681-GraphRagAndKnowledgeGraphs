"""Paired bootstrap 95% confidence intervals for accuracy differences (REPORT.md section 7, item 5).

Resamples the benchmark questions with replacement 1000 times; for each resample it takes the
difference in mean judged score between two systems on the SAME questions, then reports the
2.5% and 97.5% percentiles. An interval that contains 0 means there is not enough evidence that
one system is better than the other.

    python scripts/bootstrap_ci.py
"""
from __future__ import annotations

import json
import random
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "out" / "bench_results.jsonl"
N_RESAMPLES = 1000
SEED = 17
PAIRS = [("flat", "closed_book"), ("flat", "agentic"), ("flat", "wiki"), ("flat", "graph"),
         ("flat", "hybrid"), ("wiki", "graph"), ("hybrid", "graph")]


def main() -> None:
    rows = [json.loads(line) for line in RESULTS.read_text(encoding="utf-8").splitlines() if line.strip()]
    score = {(r["system"], r["id"]): r["score"] for r in rows}   # last row wins on reruns
    ids = sorted({r["id"] for r in rows})

    rng = random.Random(SEED)
    samples = [[rng.choice(ids) for _ in ids] for _ in range(N_RESAMPLES)]
    lo_idx, hi_idx = int(0.025 * N_RESAMPLES) - 1, int(0.975 * N_RESAMPLES) - 1

    def mean_diff(a: str, b: str, qs: list[str]) -> float:
        return sum(score[(a, q)] - score[(b, q)] for q in qs) / len(qs)

    print(f"{len(ids)} questions, {N_RESAMPLES} paired resamples, seed {SEED}")
    for a, b in PAIRS:
        if not all((s, q) in score for s in (a, b) for q in ids):
            print(f"{a} - {b}: skipped (missing results)")
            continue
        diffs = sorted(mean_diff(a, b, s) for s in samples)
        obs, lo, hi = mean_diff(a, b, ids), diffs[lo_idx], diffs[hi_idx]
        verdict = "contains 0" if lo <= 0 <= hi else "excludes 0"
        print(f"{a:7s} - {b:11s}: {100 * obs:+5.1f} pp  95% CI [{100 * lo:+5.1f}, {100 * hi:+5.1f}]  {verdict}")


if __name__ == "__main__":
    main()
