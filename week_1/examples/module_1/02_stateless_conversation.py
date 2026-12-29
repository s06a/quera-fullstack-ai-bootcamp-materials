"""Module 1 Demo 2: LLMs are stateless—input token billing grows every turn."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

TURNS = ["What is a Python dataclass?", "Give one benefit over a dict.", "Show a 1-line example."]
MOCKS = ["Auto-generates __init__ and __repr__.", "Typed attribute access beats string keys.", "@dataclass class User: name: str"]


def main() -> None:
    print_banner("Stateless Function Call & Cumulative Tokens")
    history = [{"role": "system", "content": "You are a concise Python tutor (1 sentence max)."}]
    total_in = 0
    for user_msg, mock_reply in zip(TURNS, MOCKS):
        history.append({"role": "user", "content": user_msg})
        resp = call_llm(history, max_tokens=60, mock_fn=lambda m, _t, r=mock_reply: LLMResponse(r, estimate_messages_tokens(m), 0, 10, 15.0))
        history.append({"role": "assistant", "content": resp.text})
        total_in += resp.prompt_tokens
        print(f"msgs={len(history)-1} | turn_in={resp.prompt_tokens} | cumulative_in={total_in} | reply={resp.text}")


if __name__ == "__main__":
    main()
