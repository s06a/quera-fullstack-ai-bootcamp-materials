"""Exercise 3.3: Deduplicate & Resolve Conflicting/Deprecated Policies.

Why this matters:
- Passing outdated or deprecated rules alongside current rules causes silent policy violations
  and makes customers receive contradictory answers depending on chunk order.

The catch:
- Watch `c1` carefully: it has the HIGHEST `authority=3`, so sorting by `(authority, effective_date)`
  alone without checking `status != "deprecated"` first would wrongly pick deprecated `c1`!

Wrong (current bug) vs. Right (expected fix):
- Wrong: returning `chunks` unfiltered (keeping deprecated `c1` and stale `c2`).
- Right: skipping `ch.get("status") == "deprecated"` first, then retaining only the single chunk
  per `policy_family` with the highest `(authority, effective_date)`.

What you should understand & how to verify:
- Resolve status and version conflicts deterministically in Python before calling the LLM.
- Run this script: the assertion verifies exactly 2 active winners remain: `refund -> c3`, `sla -> c4`.
"""
from __future__ import annotations

CHUNKS = [
    {"id": "c1", "policy_family": "refund", "authority": 3, "effective_date": "2026-01-01", "status": "deprecated"},
    {"id": "c2", "policy_family": "refund", "authority": 2, "effective_date": "2024-06-01", "status": "active"},
    {"id": "c3", "policy_family": "refund", "authority": 2, "effective_date": "2026-10-01", "status": "active"},
    {"id": "c4", "policy_family": "sla", "authority": 1, "effective_date": "2026-03-01", "status": "active"},
]


def resolve_active_policies(chunks: list[dict]) -> list[dict]:
    # BUG: returns deprecated and superseded policies unchanged!
    return chunks


def main() -> None:
    res = resolve_active_policies(CHUNKS)
    by_topic = {c["policy_family"]: c["id"] for c in res}
    assert len(res) == 2 and by_topic == {"refund": "c3", "sla": "c4"}, f"FAIL: got {res}"
    print(
        f"\n  ✓ PASS  Exercise 3.3: Policy Conflict Resolution\n"
        f"  {'─' * 52}\n"
        f"    active_winners : {by_topic}"
    )


if __name__ == "__main__":
    main()
