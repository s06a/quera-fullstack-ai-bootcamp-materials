"""Module 1 Demo 3: Prefix Locality & KV-Cache Invalidation.

Why this matters:
- Prefix KV caching is often the highest-ROI optimization in LLM apps, cutting both Time to First
  Token (TTFT) and input token cost (often 50-90% on cached reads).

The catch:
- Prefix caching matches STRICTLY from token #1. It does NOT match similar paragraphs later in the
  prompt—one changed character (timestamp, request ID, user ID) at the top invalidates the entire
  prefix behind it.
- Note when running: some providers enforce a minimum prefix size (often 1024+ tokens) or allocate
  KV cache in fixed-size blocks (e.g., 256 tokens), so `live_hit_%` may be `0.0%` on short prompts
  or trail `est_hit_%` due to block rounding.

Wrong vs. Right:
- Wrong (`BAD`): placing volatile metadata (`t=... u=... r=...`) above `STATIC_POLICY`, dropping
  the shared prefix to just a few characters (`est_hit_%` < 1%).
- Right (`GOOD`): keeping immutable policy first and moving volatile metadata into the user turn
  (`est_hit_%` near 99%).

What this demo does & what to look for:
- Adds a fresh `run_id` per run so hardcoded prompts don't accidentally hit a warm cache from a
  previous execution.
- Compares exact shared prefix chars/tokens plus `est_hit_%` (eligible prefix share), live
  `cached_tokens` / `live_hit_%` (actual provider cache hit), and `latency`.
- Focus on the jump in both `est_hit_%` and `live_hit_%` from `BAD` to `GOOD`.
"""
from __future__ import annotations

import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, count_tokens_approx, print_banner, print_section, print_table, shared_prefix_chars

STATIC_POLICY = "You are a support specialist.\n" + "\n".join(
    f"Rule {i}: Verify account status and cite policy section {i}." for i in range(1, 22)
)


def main() -> None:
    print_banner("Prefix KV-Cache Locality")
    run_id = uuid4().hex[:6]
    pairs = [
        (
            "BAD (volatile top)",
            [
                {"role": "system", "content": f"t=10:00:01 u=1 r={run_id}\n{STATIC_POLICY}"},
                {"role": "user", "content": "Reset MFA?"},
            ],
            [
                {"role": "system", "content": f"t=10:00:09 u=2 r={run_id}\n{STATIC_POLICY}"},
                {"role": "user", "content": "Export PDF?"},
            ],
        ),
        (
            "GOOD (static top)",
            [
                {"role": "system", "content": STATIC_POLICY},
                {"role": "user", "content": f"t=10:00:01 u=1 r={run_id}\nReset MFA?"},
            ],
            [
                {"role": "system", "content": STATIC_POLICY},
                {"role": "user", "content": f"t=10:00:09 u=2 r={run_id}\nExport PDF?"},
            ],
        ),
    ]
    rows = []
    for label, m1, m2 in pairs:
        p1 = m1[0]["content"] + "\n" + m1[1]["content"]
        p2 = m2[0]["content"] + "\n" + m2[1]["content"]
        common = shared_prefix_chars(p1, p2)
        ctoks = count_tokens_approx(p1[:common])
        est_hit_pct = (common / len(p2) * 100) if p2 else 0.0

        call_llm(m1, max_tokens=40)
        r2 = call_llm(m2, max_tokens=40)
        prompt_toks = (
            getattr(r2, "input_tokens", None)
            or getattr(r2, "prompt_tokens", None)
            or count_tokens_approx(p2)
        )
        live_hit_pct = (r2.cached_tokens / prompt_toks * 100) if prompt_toks else 0.0

        rows.append(
            [
                label,
                common,
                f"~{ctoks}",
                f"{est_hit_pct:.1f}%",
                r2.cached_tokens,
                f"{live_hit_pct:.1f}%",
                f"{r2.latency_ms:.0f}ms",
            ]
        )

    print_section("Prefix Sharing Comparison")
    print_table(
        ["Layout", "shared_chars", "est_shared_tok", "est_hit_%", "call2_cached", "live_hit_%", "latency"],
        rows,
        ["<", ">", ">", ">", ">", ">", ">"],
    )


if __name__ == "__main__":
    main()