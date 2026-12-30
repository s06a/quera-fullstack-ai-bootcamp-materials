"""Module 3 Demo 4: Deduplication & Resolving Conflicting/Stale Policies.

Why this matters:
- Real enterprise corpora contain drafts, duplicates, and superseded handbooks. Feeding both
  "30-day refund (2024)" and "14-day refund (2026)" into context forces the LLM to flip a coin.

The catch:
- Never rely on prompt wording alone to pick the latest policy when metadata already knows which
  chunk is `deprecated` or superseded. Conversely, if two active documents have identical authority
  and effective date and genuinely contradict each other, surface the conflict explicitly instead
  of silently guessing.

Wrong vs. Right:
- Wrong: passing duplicate copies and deprecated policy versions straight into the prompt.
- Right: dropping `status == "deprecated"` and keeping only the highest `(authority, effective_date)`
  chunk per `policy_family` deterministically before generation.

What this demo does & what to look for:
- Reduces 4 messy chunks down to 2 active unique policies (`p_new`, `s_sla`) before calling the live
  LLM to confirm the 14-day window.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_block, print_kv, print_section, print_table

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
    kept_ids = {c["id"] for c in clean}
    print_section("Policy Conflict Resolution")
    print_table(
        ["ID", "Family", "Auth", "Effective", "Status", "Kept?"],
        [
            [c["id"], c["policy_family"], c["authority"], c["effective_date"], c["status"], format_status(c["id"] in kept_ids, "KEEP", "DROP")]
            for c in CHUNKS
        ],
        ["<", "<", ">", "<", "<", "<"],
    )
    print_kv("Reduction", f"{len(CHUNKS)} chunks -> {len(clean)} active unique")
    ctx = "\n".join(c["text"] for c in clean)
    resp = call_llm(
        [{"role": "user", "content": f"Policies:\n{ctx}\nWhat is the annual refund window?"}],
        max_tokens=30,
    )
    print_section("Live Query")
    print_block("LLM Answer", resp.text)


if __name__ == "__main__":
    main()
