"""Module 1 Demo 3: Prefix Locality & KV-Cache Invalidation.

Why this matters:
- Prefix KV caching is often the highest-ROI optimization in LLM apps, cutting both Time to First
  Token (TTFT) and input token cost (often 50-90% on cached reads).

The catch:
- Prefix caching matches STRICTLY from token #1. It does NOT match similar paragraphs later in the
  prompt—one changed character (timestamp, request ID, user ID) at the top invalidates the entire
  prefix behind it.
- Note when running: some providers enforce a minimum prefix size (often 1024+ tokens) before
  activating caching, so `call2 cached=0` on this short demo does not mean the layout is wrong.

Wrong vs. Right:
- Wrong (`BAD`): placing `t=... u=...` above `STATIC_POLICY`, dropping shared prefix to ~2 chars.
- Right (`GOOD`): keeping immutable policy first and moving volatile metadata into the user turn.

What this demo does & what to look for:
- Compares exact shared prefix chars/tokens (`shared`) plus live `cached_tokens` and `latency`.
- Focus on the huge jump in `shared` prefix length from `BAD` to `GOOD`—that is what unlocks KV
  cache reuse in production.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, count_tokens_approx, print_banner, print_section, print_table, shared_prefix_chars

STATIC_POLICY = "You are a support specialist.\n" + "\n".join(
    f"Rule {i}: Verify account status and cite policy section {i}." for i in range(1, 22)
)


def main() -> None:
    print_banner("Prefix KV-Cache Locality")
    pairs = [
        (
            "BAD (volatile top)",
            [{"role": "system", "content": f"t=10:00:01 u=1\n{STATIC_POLICY}"}, {"role": "user", "content": "Reset MFA?"}],
            [{"role": "system", "content": f"t=10:00:09 u=2\n{STATIC_POLICY}"}, {"role": "user", "content": "Export PDF?"}],
        ),
        (
            "GOOD (static top)",
            [{"role": "system", "content": STATIC_POLICY}, {"role": "user", "content": "t=10:00:01 u=1\nReset MFA?"}],
            [{"role": "system", "content": STATIC_POLICY}, {"role": "user", "content": "t=10:00:09 u=2\nExport PDF?"}],
        ),
    ]
    rows = []
    for label, m1, m2 in pairs:
        common = shared_prefix_chars(m1[0]["content"] + "\n" + m1[1]["content"], m2[0]["content"] + "\n" + m2[1]["content"])
        ctoks = count_tokens_approx(m1[0]["content"][:common])
        call_llm(m1, max_tokens=40)
        r2 = call_llm(m2, max_tokens=40)
        rows.append([label, common, f"~{ctoks}", r2.cached_tokens, f"{r2.latency_ms:.0f}ms"])
    print_section("Prefix Sharing Comparison")
    print_table(
        ["Layout", "shared_chars", "est_shared_tok", "call2_cached", "latency"],
        rows,
        ["<", ">", ">", ">", ">"],
    )


if __name__ == "__main__":
    main()
