"""Exercise 3.2: Replace raw BM25+cosine addition with Reciprocal Rank Fusion (1 / (k + rank))."""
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
    print(f"PASS: RRF fused ranking = {fused}")


if __name__ == "__main__":
    main()
