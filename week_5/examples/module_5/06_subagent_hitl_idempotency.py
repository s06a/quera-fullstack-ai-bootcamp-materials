"""Module 5 Demo 6: Map-reduce sub-agents, HITL approval preview, and idempotency ledger."""
from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner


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
    print(f"Flagged: {flagged}")
    ledger: dict = {}
    calls = 0

    def refund(inv: str, amt: int) -> dict:
        nonlocal calls; calls += 1
        return {"status": "refunded", "invoice": inv, "usd": amt}

    r1 = execute_with_ledger(ledger, "run_7:step_4:refund", refund, "INV-88", 49)
    r2 = execute_with_ledger(ledger, "run_7:step_4:refund", refund, "INV-88", 49)
    print(f"Call 1={r1} | Retry={r2} | API calls={calls}")
    resp = call_llm(
        [{"role": "user", "content": f"Summarize: {r1}"}], max_tokens=30,
        mock_fn=lambda m, _t: LLMResponse("Refunded $49 on INV-88 once after HITL approval.", estimate_messages_tokens(m), 0, 10, 12.0),
    )
    print(f"Summary: {resp.text}")


if __name__ == "__main__":
    main()
