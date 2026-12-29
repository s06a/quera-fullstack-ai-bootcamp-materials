"""Exercise 3.1: Enforce tenant_id ACL filter INSIDE retrieval before slicing top_k."""
from __future__ import annotations

DOCS = [
    {"id": "d1", "tenant_id": "acme", "score": 0.98},
    {"id": "d2", "tenant_id": "acme", "score": 0.95},
    {"id": "d3", "tenant_id": "beta", "score": 0.72},
    {"id": "d4", "tenant_id": "beta", "score": 0.68},
]


def retrieve(docs: list[dict], tenant_id: str, top_k: int = 2) -> list[dict]:
    # BUG: takes global top_k BEFORE checking tenant_id ACL!
    top = sorted(docs, key=lambda d: d["score"], reverse=True)[:top_k]
    return [d for d in top if d["tenant_id"] == tenant_id]


def main() -> None:
    hits = retrieve(DOCS, "beta", top_k=2)
    assert len(hits) == 2 and all(d["tenant_id"] == "beta" for d in hits), f"FAIL: got {hits}"
    print(f"PASS: authorized docs only = {[d['id'] for d in hits]}")


if __name__ == "__main__":
    main()
