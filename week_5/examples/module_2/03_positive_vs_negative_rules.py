"""Module 2 Demo 3: Fragile Negative Rules vs. Positive Output Contracts.

Why this matters:
- Telling a model what NOT to do leaves it guessing what good output looks like and makes
  downstream code unable to detect missing-evidence answers reliably.

The catch:
- "Ironic attention": writing `Do not mention AcmeCorp` puts the token `AcmeCorp` straight into
  the model's working memory (the "don't think of a pink elephant" trap). Likewise, saying `Never
  guess` without specifying an exact fallback string produces inconsistent, chatty refusals.

Wrong vs. Right:
- Wrong (`NEGATIVE`): vague prohibitions (`Don't be verbose. Never guess. Do not mention AcmeCorp.`).
- Right (`POSITIVE`): concrete length budget (`<=2 sentences`) plus a machine-checkable fallback
  token (`INSUFFICIENT_EVIDENCE`).

What this demo does & what to look for:
- Asks an unanswerable question under both system prompts—compare how `POSITIVE` yields an exact,
  parseable fallback token your application code can branch on cleanly.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_kv, print_section

DOCS = "Standard SLA is 99.9%. Maintenance is Sundays 02:00 UTC."
Q = "What is the refund amount for dedicated-cluster downtime?"


def main() -> None:
    print_banner("Negative Rules vs. Positive Contracts")
    cases = [
        ("NEGATIVE", "Don't be verbose. Never guess. Do not mention AcmeCorp."),
        ("POSITIVE", "Answer from <docs> in <=2 sentences. If missing, output exactly: INSUFFICIENT_EVIDENCE"),
    ]
    print_section("Unanswerable Question")
    print_kv("Docs", DOCS)
    print_kv("Question", Q)
    print_section("Responses")
    for label, sys_p in cases:
        resp = call_llm(
            [{"role": "system", "content": sys_p}, {"role": "user", "content": f"<docs>{DOCS}</docs>\nQ: {Q}"}],
            max_tokens=50,
        )
        print_block(label, resp.text)


if __name__ == "__main__":
    main()
