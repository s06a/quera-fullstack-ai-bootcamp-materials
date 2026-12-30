"""Exercise 4.2: Soft-Archive Overwritten Memory Facts.

Why this matters:
- Overwriting memory blindly destroys audit trails and leaves your assistant unable to answer
  historical questions ("What was our budget before December?").

The catch:
- Only archive when the key already exists AND its value actually changed (avoid flooding
  `_history` with redundant no-op updates), and append a *copy* (`{**prev, ...}`) rather than
  mutating the old dict in place before replacing `store[key]`.

Wrong (current bug) vs. Right (expected fix):
- Wrong: `store[key] = {...}` erases `$50k` forever.
- Right: copy the old record into `store.setdefault("_history", [])` with `status="superseded"`
  and `valid_to=now_iso`, then write the new active `$75k` record.

What you should understand & how to verify:
- Version mutable semantic memory temporally instead of deleting history.
- Run this script: assertions verify `$75k` is active and `$50k` sits in `_history` marked
  `superseded` with `valid_to="2026-12-01"`.
"""
from __future__ import annotations


def upsert_fact(store: dict, key: str, new_value: str, now_iso: str) -> None:
    # BUG: overwrites without keeping history!
    store[key] = {"value": new_value, "status": "active", "valid_from": now_iso}


def main() -> None:
    s: dict = {}
    upsert_fact(s, "budget", "$50k", "2026-10-01")
    upsert_fact(s, "budget", "$75k", "2026-12-01")
    h = s.get("_history", [])
    assert s["budget"]["value"] == "$75k" and len(h) == 1
    assert h[0]["value"] == "$50k" and h[0]["status"] == "superseded" and h[0].get("valid_to") == "2026-12-01"
    print(
        f"\n  ✓ PASS  Exercise 4.2: Temporal Fact Soft-Archiving\n"
        f"  {'─' * 52}\n"
        f"    active  : {s['budget']['value']} (from {s['budget']['valid_from']})\n"
        f"    history : {h[0]['value']} ({h[0]['status']}, valid_to={h[0]['valid_to']})"
    )


if __name__ == "__main__":
    main()
