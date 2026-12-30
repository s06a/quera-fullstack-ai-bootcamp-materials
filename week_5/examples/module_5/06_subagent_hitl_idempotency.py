"""Module 5 Demo 6: Map-Reduce Sub-Agents, HITL & Idempotency Ledger.

Why this matters:
- Reading dozens of tickets in one giant window ruins accuracy, and retrying a timed-out refund
  call without an idempotency ledger literally double-charges or double-refunds customers.

The catch:
- An in-memory Python `ledger` dict teaches the pattern cleanly here, but in production it MUST
  live in a transactional database—and you should also forward the deterministic idempotency key
  (`run_7:step_4:refund`) to the downstream payment API so process crashes never double-execute.

Wrong vs. Right:
- Wrong: stuffing all raw tickets into one agent loop and executing side effects directly on retries.
- Right: scanning tickets in parallel isolated map calls, keeping only flagged items, and guarding
  side effects with deterministic idempotency keys (`replayed=True` on retry).

What this demo does & what to look for:
- Filters 3 tickets down to 1 flagged duplicate charge, calls `refund()` twice through the ledger,
  and prints `API calls=1` and `replayed=True` alongside a 1-sentence live LLM summary.
"""
from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_block, print_json, print_kv, print_section, print_table


def execute_with_ledger(ledger: dict, key: str, fn, *args) -> dict:
    if key in ledger:
        return {**ledger[key], "replayed": True}
    res = fn(*args)
    ledger[key] = res
    return {**res, "replayed": False}


def main() -> None:
    print_banner("Sub-Agent Isolation + HITL + Idempotency")
    tickets = ["Login slow", "Duplicate charge $49 on INV-88", "Dark mode idea"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        flagged = [r for r in pool.map(lambda d: {"doc": d, "dup": "duplicate charge" in d.lower()}, tickets) if r["dup"]]
    print_section("Map-Reduce Ticket Triage")
    print_json("Flagged Tickets", flagged)
    ledger: dict = {}
    calls = 0

    def refund(inv: str, amt: int) -> dict:
        nonlocal calls; calls += 1
        return {"status": "refunded", "invoice": inv, "usd": amt}

    r1 = execute_with_ledger(ledger, "run_7:step_4:refund", refund, "INV-88", 49)
    r2 = execute_with_ledger(ledger, "run_7:step_4:refund", refund, "INV-88", 49)
    print_section("Idempotency Ledger")
    print_table(
        ["Attempt", "Invoice", "USD", "Status", "Replayed?"],
        [
            ["Call 1", r1["invoice"], f"${r1['usd']}", r1["status"], format_status(not r1["replayed"], "LIVE", "REPLAY")],
            ["Retry", r2["invoice"], f"${r2['usd']}", r2["status"], format_status(not r2["replayed"], "LIVE", "REPLAY")],
        ],
        ["<", "<", ">", "<", "<"],
    )
    print_kv("Underlying API calls", calls)
    resp = call_llm(
        [{"role": "user", "content": f"Summarize in one short sentence: {r1}"}],
        max_tokens=40,
    )
    print_section("Customer Summary")
    print_block("LLM", resp.text)


if __name__ == "__main__":
    main()
