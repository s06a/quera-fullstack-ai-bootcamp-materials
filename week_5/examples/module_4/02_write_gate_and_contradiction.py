"""Module 4 Demo 2: Temporal soft-archiving on contradicted memory facts."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner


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
    print(f"Active : {store['user.city']}\nHistory: {store['_history']}")
    resp = call_llm(
        [{"role": "user", "content": f"Memory={store}\nCurrent and previous city?"}], max_tokens=40,
        mock_fn=lambda m, _t: LLMResponse("Now Seattle; previously NYC.", estimate_messages_tokens(m), 0, 6, 12.0),
    )
    print(f"LLM    : {resp.text}")


if __name__ == "__main__":
    main()
