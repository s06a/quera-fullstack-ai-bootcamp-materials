"""Exercise 4.2: Soft-archive old values (status='superseded', valid_to=now_iso) in store['_history']."""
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
    print("PASS: temporal soft-archive history preserved.")


if __name__ == "__main__":
    main()
