"""Module 1 Demo 3: Prefix locality for KV-cache hits (bad vs. good layout)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, count_tokens_approx, estimate_messages_tokens, print_banner, shared_prefix_chars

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
    for label, m1, m2 in pairs:
        common = shared_prefix_chars(m1[0]["content"] + "\n" + m1[1]["content"], m2[0]["content"] + "\n" + m2[1]["content"])
        ctoks = count_tokens_approx(m1[0]["content"][:common])
        r1 = call_llm(m1, max_tokens=40, mock_fn=lambda m, _t: LLMResponse("Open Security.", estimate_messages_tokens(m), 0, 4, 25.0))
        r2 = call_llm(m2, max_tokens=40, mock_fn=lambda m, _t, c=ctoks: LLMResponse("Open Billing.", estimate_messages_tokens(m), c, 4, 15.0))
        print(f"{label:<19} | shared={common:<4} chars (~{ctoks:<3} tok) | call2 cached={r2.cached_tokens} latency={r2.latency_ms:.0f}ms")


if __name__ == "__main__":
    main()
