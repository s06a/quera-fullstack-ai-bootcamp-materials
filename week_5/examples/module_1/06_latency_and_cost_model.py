"""Module 1 Demo 6: Latency Drivers & Monthly Token Unit Economics.

Why this matters:
- Input tokens drive Time to First Token (TTFT), while output tokens dominate both total streaming
  latency (decode is strictly sequential, one token at a time) and token cost (typically 3x-10x
  more expensive per token than input).

The catch:
- "Shorter prompts are always cheaper" is false if a vague prompt makes the model ramble for
  hundreds of extra output tokens or trigger retries.
- Rate cards differ by provider, so the monthly projection here uses illustrative pricing
  ($3.00 uncached in / $0.30 cached in / $15.00 out per 1M tokens)—swap in your real rates.

Wrong vs. Right:
- Wrong: asking for open-ended prose with large uncached context and ignoring output length caps.
- Right: constraining output length (`2 short sentences`, `max_tokens`), trimming input, and using
  prefix caching so repeated context bills at the cheaper cached rate.

What this demo does & what to look for:
- Compares live output tokens and latency between a verbose (`max_tokens=200`) and concise
  (`max_tokens=50`) answer on the same topic, then prints projected spend at 100k req/mo.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, estimate_request_cost, print_banner, print_kv, print_section, print_table


def main() -> None:
    print_banner("Latency & Monthly Cost Modeling")
    r_bad = call_llm(
        [{"role": "user", "content": "Explain KV caching in full detail with analogies."}],
        max_tokens=200,
    )
    r_good = call_llm(
        [{"role": "user", "content": "Explain KV caching in 2 short sentences."}],
        max_tokens=50,
    )
    print_section("Live Decode Comparison")
    print_table(
        ["Style", "out_tokens", "latency_ms"],
        [
            ["Verbose (max=200)", r_bad.completion_tokens, f"{r_bad.latency_ms:.0f}"],
            ["Concise (max=50)", r_good.completion_tokens, f"{r_good.latency_ms:.0f}"],
        ],
        ["<", ">", ">"],
    )
    bad = estimate_request_cost(25_000, 0, 600)
    good = estimate_request_cost(3_000, 8_000, 300)
    print_section("Projected Cost (100k req/mo, illustrative rates)")
    print_table(
        ["Profile", "Per Request", "Monthly (100k)"],
        [
            ["Unoptimized", f"${bad:.5f}", f"${bad * 100_000:,.2f}"],
            ["Optimized", f"${good:.5f}", f"${good * 100_000:,.2f}"],
        ],
        ["<", ">", ">"],
    )
    print_kv("Monthly savings", f"{(1 - good / bad) * 100:.1f}%")


if __name__ == "__main__":
    main()
