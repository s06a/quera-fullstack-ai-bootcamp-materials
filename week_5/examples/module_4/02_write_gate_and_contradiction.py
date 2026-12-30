"""Module 4 Demo 2: Temporal Fact Versioning & Contradiction Handling.

Why this matters:
- Keeping both `NYC` and `Seattle` active confuses the model into citing stale facts, while
  overwriting `NYC` destroys auditability and breaks historical questions ("Where did I live before?").

The catch:
- Notice `upsert_fact()` does NOT create history entries when the value is unchanged—only when a
  contradiction occurs (`prev["value"] != value`). It marks the prior record `status="superseded"`
  with `valid_to` so current truth and past timeline never collide.

Wrong vs. Right:
- Wrong: blindly overwriting `store[key]`, or appending contradictory active records side by side.
- Right: soft-archiving the old record into `_history` with `status="superseded"` and `valid_to`
  before activating the new record.

What this demo does & what to look for:
- Updates `user.city` from `NYC` to `Seattle`, prints `Active` vs. `History`, and asks the live LLM
  for both cities—watch how cleanly temporal metadata removes ambiguity.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_json, print_section


def upsert_fact(store: dict, key: str, value: str, now_iso: str, src_id: str) -> None:
    prev = store.get(key)
    if prev and prev["value"] != value:
        store.setdefault("_history", []).append({**prev, "status": "superseded", "valid_to": now_iso})
    store[key] = {"value": value, "status": "active", "valid_from": now_iso, "src": src_id}


def main() -> None:
    print_banner("Temporal Fact Versioning & Contradictions")
    store: dict = {}
    upsert_fact(store, "user.city", "NYC", "2026-09-01", "msg_10")
    upsert_fact(store, "user.city", "Seattle", "2026-12-20", "msg_42")
    print_section("Versioned Memory Store")
    print_json("Active (user.city)", store["user.city"])
    print_json("History (_history)", store["_history"])
    resp = call_llm(
        [{"role": "user", "content": f"Memory={store}\nCurrent and previous city?"}],
        max_tokens=40,
    )
    print_section("Live Query")
    print_block("LLM Answer", resp.text)


if __name__ == "__main__":
    main()
