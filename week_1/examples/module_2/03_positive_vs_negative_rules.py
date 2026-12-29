"""Module 2 Demo 3: Fragile negative rules vs. concrete positive output contracts."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

DOCS = "Standard SLA is 99.9%. Maintenance is Sundays 02:00 UTC."
Q = "What is the refund amount for dedicated-cluster downtime?"


def main() -> None:
    print_banner("Negative Rules vs. Positive Contracts")
    cases = [
        ("NEGATIVE", "Don't be verbose. Never guess. Do not mention AcmeCorp.", "Unlike AcmeCorp, I shouldn't guess about enterprise credits."),
        ("POSITIVE", "Answer from <docs> in <=2 sentences. If missing, output exactly: INSUFFICIENT_EVIDENCE", "INSUFFICIENT_EVIDENCE"),
    ]
    for label, sys_p, mock_out in cases:
        resp = call_llm(
            [{"role": "system", "content": sys_p}, {"role": "user", "content": f"<docs>{DOCS}</docs>\nQ: {Q}"}],
            max_tokens=50, mock_fn=lambda m, _t, o=mock_out: LLMResponse(o, estimate_messages_tokens(m), 0, 8, 14.0),
        )
        print(f"{label:<8} | {resp.text}")


if __name__ == "__main__":
    main()
