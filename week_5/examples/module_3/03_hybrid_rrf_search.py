"""Module 3 Demo 3: Hybrid Search & Reciprocal Rank Fusion (RRF).

Why this matters:
- Dense vector search struggles on exact IDs (`ERR_TLS_4092`, invoice codes), while keyword search
  (BM25) misses paraphrases (`stop my card from renewing` vs. `cancel automatic renewal`).

The catch:
- You cannot simply add BM25 scores (~0-20) to cosine similarity (0-1)—the larger scale swallows
  the smaller one. RRF avoids magic weight tuning by summing `1 / (k + rank)` over *ranks* instead
  of raw scores. (Note: this tiny demo mocks dense embeddings with synonym expansion so it runs
  with zero extra dependencies.)

Wrong vs. Right:
- Wrong: vector-only search, keyword-only search, or adding incompatible raw scores together.
- Right: running both lexical and semantic retrieval in parallel and fusing rankings with RRF.

What this demo does & what to look for:
- Prints `BM25`, `Dense`, and `RRF` lists for both a synonym query and an exact error-code query,
  then answers using the top matched doc (`doc_b`).
"""
from __future__ import annotations

import math, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_section, print_table

CORPUS = {
    "doc_a": "To cancel automatic renewal, open Billing > Subscription and toggle Auto-Renew off.",
    "doc_b": "Error code ERR_TLS_4092 means the client certificate expired; renew in Settings.",
    "doc_c": "Card declines happen when banks flag recurring billing charges.",
    "doc_d": "Team onboarding: invite members, assign RBAC roles, enable SSO.",
}
SYNONYMS = {"stop": "cancel", "card": "subscription", "renewing": "renewal", "tls": "certificate"}


def tok(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())


def keyword_rank(query: str) -> list[str]:
    q = set(tok(query))
    return [d for d, _ in sorted(((k, sum(tok(v).count(t) * (1 + math.log(1 + len(t))) for t in q)) for k, v in CORPUS.items()), key=lambda x: x[1], reverse=True)]


def semantic_rank(query: str) -> list[str]:
    q = set(tok(query)) | {SYNONYMS[t] for t in tok(query) if t in SYNONYMS}
    return [d for d, _ in sorted(((k, len(q & set(tok(v))) / max(1, math.sqrt(len(q) * len(set(tok(v)))))) for k, v in CORPUS.items()), key=lambda x: x[1], reverse=True)]


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for r in rankings:
        for rank, doc_id in enumerate(r, 1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return [d for d, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True)]


def main() -> None:
    print_banner("Hybrid Search + Reciprocal Rank Fusion")
    for q in ["How do I stop my card from renewing?", "Fix ERR_TLS_4092 failure"]:
        bm25, dense = keyword_rank(q), semantic_rank(q)
        fused = rrf_fuse([bm25, dense])
        print_section(f"Query: {q}")
        print_table(
            ["Rank", "BM25", "Dense (synonym)", "RRF Fused"],
            [[i + 1, bm25[i], dense[i], fused[i]] for i in range(len(fused))],
            [">", "<", "<", "<"],
        )
    resp = call_llm(
        [{"role": "user", "content": f"Context: {CORPUS['doc_b']}\nHow do I fix ERR_TLS_4092?"}],
        max_tokens=40,
    )
    print_section("Live Answer from Top Hit (doc_b)")
    print_block("LLM Answer", resp.text)


if __name__ == "__main__":
    main()
