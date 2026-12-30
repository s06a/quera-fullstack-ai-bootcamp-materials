"""Module 1 Demo 1: Prompt vs. Runtime Context (`ContextPayload`).

Why this matters:
- Teams often blame "the prompt" or "the model getting dumber" when accuracy drops or bills spike.
  In production, the prompt usually stays fixed while the surrounding runtime context silently fills
  with stale docs, debug flags, and unrelated chat history.

The catch:
- A strong model may STILL answer `14 days` correctly on the `NOISY` call here. Do not let that
  fool you: you still paid extra input tokens/latency, and conflicting stale rules + filler noise
  trigger context rot and wrong answers once payloads scale up.

Wrong vs. Right:
- Wrong: dumping deprecated policies, debug metadata, filler release notes, and small talk into
  every call just in case.
- Right: assembling a typed `ContextPayload` containing only minimal metadata and the active rule.

What this demo does & what to look for:
- Sends the exact same `POLICY` and `QUESTION` twice: once `CLEAN`, once `NOISY`.
- Compare `in_tokens` between both lines and understand that prompt quality is bounded by context
  hygiene (cost, latency, and signal-to-noise ratio).
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_kv, print_section, print_table


@dataclass
class ContextPayload:
    system_policy: str
    runtime_metadata: str
    retrieved_docs: list[str]
    history: list[dict[str, str]]
    user_query: str

    def to_messages(self) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": self.system_policy},
            {"role": "system", "content": f"Metadata: {self.runtime_metadata}\n\n" + "\n\n".join(self.retrieved_docs)},
            *self.history,
            {"role": "user", "content": self.user_query},
        ]


POLICY = "You are a concise billing assistant. Answer strictly from docs. State exact refund window in days."
QUESTION = "Can I get a refund on an annual plan after 10 days?"


def main() -> None:
    print_banner("Prompt vs. Runtime Context")
    clean = ContextPayload(POLICY, "plan=annual", ["[2026 Policy] Annual plans: 14-day prorated refund."], [], QUESTION)
    noisy = ContextPayload(
        POLICY, "plan=annual, debug=true",
        ["[DEPRECATED_2024] Annual plans: 30-day refund.", "Release note: dark mode. " * 25, "[2026 Policy] Annual plans: 14-day prorated refund."],
        [{"role": "user", "content": "Hi!"}, {"role": "assistant", "content": "Hello!"}], QUESTION,
    )
    results = []
    for label, payload in [("CLEAN", clean), ("NOISY", noisy)]:
        resp = call_llm(payload.to_messages())
        results.append((label, resp))
    print_section("Token Usage")
    print_table(
        ["Payload", "in_tokens", "out_tokens", "latency_ms"],
        [[label, r.prompt_tokens, r.completion_tokens, f"{r.latency_ms:.0f}"] for label, r in results],
        ["<", ">", ">", ">"],
    )
    extra = results[1][1].prompt_tokens - results[0][1].prompt_tokens
    print_kv("Noise overhead", f"+{extra} input tokens")
    print_section("Model Replies")
    for label, r in results:
        print_block(label, r.text)


if __name__ == "__main__":
    main()
