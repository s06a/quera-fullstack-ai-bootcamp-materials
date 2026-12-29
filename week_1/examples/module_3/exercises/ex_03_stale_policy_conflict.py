"""Exercise 3.3: Drop deprecated chunks and keep highest (authority, effective_date) per policy_family."""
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
    print(f"PASS: resolved policies = {by_topic}")


if __name__ == "__main__":
    main()
