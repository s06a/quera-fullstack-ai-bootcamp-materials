"""Module 3 Demo 4: Deduplication and resolving stale vs. superseding policies."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

CHUNKS = [
    {"id": "p_old", "policy_family": "annual_refund", "authority": 1, "effective_date": "2024-01-01", "status": "deprecated", "text": "Annual plans: 30-day refund window."},
    {"id": "p_new", "policy_family": "annual_refund", "authority": 2, "effective_date": "2026-10-01", "status": "active", "text": "Annual plans: 14-day refund window."},
    {"id": "p_dup", "policy_family": "annual_refund", "authority": 2, "effective_date": "2026-10-01", "status": "active", "text": "Annual plans: 14-day refund window."},
    {"id": "s_sla", "policy_family": "uptime_sla", "authority": 2, "effective_date": "2026-05-01", "status": "active", "text": "Uptime SLA target is 99.9%."},
]


def resolve_latest(chunks: list[dict]) -> list[dict]:
    best: dict[str, dict] = {}
    for ch in chunks:
        if ch.get("status") == "deprecated":
            continue
        prev = best.get(ch["policy_family"])
        if prev is None or (ch["authority"], ch["effective_date"]) > (prev["authority"], prev["effective_date"]):
            best[ch["policy_family"]] = ch
    return list(best.values())


def main() -> None:
    print_banner("Deduplication & Policy Conflict Resolution")
    clean = resolve_latest(CHUNKS)
    print(f"Input={len(CHUNKS)} -> Active unique={len(clean)}: {[c['id'] for c in clean]}")
    ctx = "\n".join(c["text"] for c in clean)
    resp = call_llm(
        [{"role": "user", "content": f"Policies:\n{ctx}\nWhat is the annual refund window?"}],
        max_tokens=30, mock_fn=lambda m, _t: LLMResponse("14 days.", estimate_messages_tokens(m), 0, 3, 12.0),
    )
    print(f"LLM Answer: {resp.text}")


if __name__ == "__main__":
    main()
