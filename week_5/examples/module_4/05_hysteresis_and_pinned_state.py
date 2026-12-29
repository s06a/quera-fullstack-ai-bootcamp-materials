"""Module 4 Demo 5: Hysteresis compaction trigger + verbatim pinned invariants."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner


def main() -> None:
    print_banner("Hysteresis Compaction & Pinned Invariants")
    limit, used = 1000, 760
    trigger, target = int(limit * 0.70), int(limit * 0.35)
    pinned = ["Do NOT edit auth.py", "Keep p95 < 150ms", "Branch: fix/checkout-pool"]
    print(f"used={used}/{limit} | trigger={trigger} | target={target} | compact={used >= trigger}")
    resp = call_llm(
        [{"role": "user", "content": "Summarize in 2 bullets (Confirmed Facts, Open Issues): DB pool exhausted; auth.py untouched; retry pending."}],
        max_tokens=50, mock_fn=lambda m, _t: LLMResponse("Confirmed: DB pool exhausted. Open: tune retries.", estimate_messages_tokens(m), 0, 10, 12.0),
    )
    print(f"Pinned : {pinned}\nSummary: {resp.text}")


if __name__ == "__main__":
    main()
