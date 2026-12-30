"""Module 1 Demo 2: Stateless API Calls & Super-Linear Token Billing.

Why this matters:
- Unbounded conversation replay is the fastest way to blow up token budgets and hit context rot
  in multi-turn chat and agent apps.

The catch:
- Many developers assume follow-up turns only bill for the new user sentence. They do not: LLM
  APIs are stateless function calls. "Chat memory" is just your app re-sending the entire history
  on every request, so cumulative input tokens grow faster than linearly (quadratically over long
  sessions) unless truncated, compacted, or cached.

Wrong vs. Right:
- Wrong: treating the API as stateful and appending messages to `history` forever.
- Right: tracking both per-turn input (`turn_in`) and cumulative input (`cumulative_in`), then
  budgeting/compacting history (see Module 4).

What this demo does & what to look for:
- Runs 3 short follow-up turns, re-sending all prior messages each time.
- Watch `turn_in` increase on every turn and `cumulative_in` climb rapidly even for 1-sentence
  questions and replies.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner

TURNS = ["What is a Python dataclass?", "Give one benefit over a dict.", "Show a 1-line example."]


def main() -> None:
    print_banner("Stateless Function Call & Cumulative Tokens")
    history = [{"role": "system", "content": "You are a concise Python tutor (1 sentence max)."}]
    total_in = 0
    for user_msg in TURNS:
        history.append({"role": "user", "content": user_msg})
        resp = call_llm(history, max_tokens=60)
        history.append({"role": "assistant", "content": resp.text})
        total_in += resp.prompt_tokens
        print(f"msgs={len(history)-1} | turn_in={resp.prompt_tokens} | cumulative_in={total_in} | reply={resp.text}")


if __name__ == "__main__":
    main()
