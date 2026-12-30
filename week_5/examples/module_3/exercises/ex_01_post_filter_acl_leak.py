"""Exercise 3.1: Enforce Tenant ACL Filtering Before `top_k` Slicing.

Why this matters:
- Vector similarity cannot enforce security or multi-tenant isolation. Post-filtering after global
  `top_k` either starves smaller tenants with 0 results or leaks private docs if a filter slips.

The catch:
- Notice why tenant `beta` gets `[]` right now: `acme`'s docs (`0.98`, `0.95`) fill both global
  `top_k=2` slots before the `tenant_id == "beta"` check ever runs!

Wrong (current bug) vs. Right (expected fix):
- Wrong: `sorted(docs, ...)[:top_k]` followed by `[d for d in top if d["tenant_id"] == tenant_id]`.
- Right: filter `[d for d in docs if d["tenant_id"] == tenant_id]` FIRST, then sort descending and
  slice `[:top_k]`.

What you should understand & how to verify:
- Always apply ACL, tenant, and status filters inside retrieval *before* ranking/slicing.
- Run this script: the assertion checks that `beta` gets both of its authorized docs (`d3`, `d4`).
"""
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
    print(
        f"\n  ✓ PASS  Exercise 3.1: Pre-Filter Tenant ACL\n"
        f"  {'─' * 52}\n"
        f"    tenant        : beta\n"
        f"    returned_docs : {[d['id'] for d in hits]}"
    )


if __name__ == "__main__":
    main()
