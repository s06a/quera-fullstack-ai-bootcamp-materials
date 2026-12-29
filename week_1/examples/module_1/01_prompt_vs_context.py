"""Module 1 Demo 1: Same prompt, different runtime context (ContextPayload)."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner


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
QUESTION = "Can I get a refund on an annual plan after 20 days?"


def mock_responder(messages: list[dict], _t) -> LLMResponse:
    toks = estimate_messages_tokens(messages)
    if "DEPRECATED_2024" in messages[1]["content"]:
        return LLMResponse("Annual plans can be refunded within 30 days (old doc).", toks, 0, 11, 20.0)
    return LLMResponse("No. Annual plans are only refundable within 14 days.", toks, 0, 11, 18.0)


def main() -> None:
    print_banner("Prompt vs. Runtime Context")
    clean = ContextPayload(POLICY, "plan=annual", ["[2026 Policy] Annual plans: 14-day prorated refund."], [], QUESTION)
    noisy = ContextPayload(
        POLICY, "plan=annual, debug=true",
        ["[DEPRECATED_2024] Annual plans: 30-day refund.", "Release note: dark mode. " * 25, "[2026 Policy] Annual plans: 14-day prorated refund."],
        [{"role": "user", "content": "Hi!"}, {"role": "assistant", "content": "Hello!"}], QUESTION,
    )
    for label, payload in [("CLEAN", clean), ("NOISY", noisy)]:
        resp = call_llm(payload.to_messages(), mock_fn=mock_responder)
        print(f"{label:<5} | in_tokens={resp.prompt_tokens:<4} | answer={resp.text}")


if __name__ == "__main__":
    main()
