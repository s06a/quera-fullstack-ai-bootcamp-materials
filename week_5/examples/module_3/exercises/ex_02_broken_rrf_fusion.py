"""Exercise 3.2: Replace Raw Score Addition with Reciprocal Rank Fusion (RRF).

Why this matters:
- Naive hybrid search fails quietly when one retriever's numeric range dwarfs the other's,
  turning "hybrid" search into keyword-only noise.

The catch:
- Here `doc_noise_kw` has BM25 `18.0` and awful vector similarity `0.10`, yet raw addition gives it
  `18.10`—beating `doc_both` (`14.91`), which ranks strongly in BOTH retrievers! Adding raw scores
  from incompatible scales always breaks ranking.

Wrong (current bug) vs. Right (expected fix):
- Wrong: sorting by `bm25_scores.get(d, 0.0) + vec_scores.get(d, 0.0)`.
- Right: sorting each dict descending into a 1-indexed rank list, summing `1.0 / (k + rank)` across
  both lists, and returning IDs sorted by fused RRF score descending.

What you should understand & how to verify:
- Fuse *ranks* (not raw scores) when combining lexical and dense retrieval.
- Run this script: the assertion verifies `doc_both` rises to index 0 ahead of `doc_noise_kw`.
"""
from __future__ import annotations


def fuse_rankings(bm25_scores: dict[str, float], vec_scores: dict[str, float], k: int = 60) -> list[str]:
    # BUG: adds incompatible raw scales (BM25 ~0-20 vs cosine 0-1)!
    ids = set(bm25_scores) | set(vec_scores)
    return sorted(ids, key=lambda d: bm25_scores.get(d, 0.0) + vec_scores.get(d, 0.0), reverse=True)


def main() -> None:
    bm25 = {"doc_noise_kw": 18.0, "doc_both": 14.0, "doc_vec": 0.2}
    vec = {"doc_both": 0.91, "doc_vec": 0.89, "doc_noise_kw": 0.10}
    fused = fuse_rankings(bm25, vec, k=60)
    assert fused[0] == "doc_both", f"FAIL: expected 'doc_both' first, got {fused}"
    print(
        f"\n  ✓ PASS  Exercise 3.2: Reciprocal Rank Fusion\n"
        f"  {'─' * 52}\n"
        f"    rrf_ranking : {' > '.join(fused)}"
    )


if __name__ == "__main__":
    main()
