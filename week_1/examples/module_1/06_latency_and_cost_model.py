"""Module 1 Demo 6: Live latency + monthly unit-economics comparison."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, estimate_request_cost, print_banner


def main() -> None:
    print_banner("Latency & Monthly Cost Modeling")
    r_bad = call_llm(
        [{"role": "user", "content": "Explain KV caching in full detail with analogies."}], max_tokens=200,
        mock_fn=lambda m, _t: LLMResponse("Long explanation..." * 10, estimate_messages_tokens(m), 0, 170, 900.0),
    )
    r_good = call_llm(
        [{"role": "user", "content": "Explain KV caching in 2 short sentences."}], max_tokens=50,
        mock_fn=lambda m, _t: LLMResponse("KV cache reuses prefix computation to cut TTFT and cost.", estimate_messages_tokens(m), 8, 14, 210.0),
    )
    print(f"Verbose: out={r_bad.completion_tokens}, latency={r_bad.latency_ms:.0f}ms | Concise: out={r_good.completion_tokens}, latency={r_good.latency_ms:.0f}ms")
    bad = estimate_request_cost(25_000, 0, 600)
    good = estimate_request_cost(3_000, 8_000, 300)
    print(f"100k req/mo: unoptimized=${bad*100_000:,.2f} vs optimized=${good*100_000:,.2f} ({(1-good/bad)*100:.1f}% saved)")


if __name__ == "__main__":
    main()
