"""Module 3 Demo 3: Hybrid keyword + semantic rank fusion via RRF."""
from __future__ import annotations

import math, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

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
        print(f"Q={q!r}\n  BM25={bm25} | Dense={dense} | RRF={fused}")
    resp = call_llm(
        [{"role": "user", "content": f"Context: {CORPUS['doc_b']}\nHow do I fix ERR_TLS_4092?"}],
        max_tokens=40, mock_fn=lambda m, _t: LLMResponse("Renew the expired client certificate in Settings.", estimate_messages_tokens(m), 0, 9, 12.0),
    )
    print(f"LLM Answer: {resp.text}")


if __name__ == "__main__":
    main()
