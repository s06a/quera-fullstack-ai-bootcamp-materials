"""Module 5 Demo 5: Step-bounded agent state machine with duplicate-call loop guard."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner


def is_loop(seen: dict[str, int], tool: str, args: dict, max_repeats: int = 2) -> bool:
    sig = f"{tool}:{json.dumps(args, sort_keys=True)}"
    seen[sig] = seen.get(sig, 0) + 1
    return seen[sig] > max_repeats


def main() -> None:
    print_banner("State Machine & Duplicate-Call Loop Guard")
    seen: dict[str, int] = {}
    calls = [("search_users", {"name": "J. Doe"})] * 3 + [("ask_user", {"q": "Exact email?"})]
    for step, (tool, args) in enumerate(calls, 1):
        if is_loop(seen, tool, args, max_repeats=2):
            print(f"Step {step}: LOOP DETECTED on {tool}({args}) -> switching to ASK_USER")
            resp = call_llm(
                [{"role": "user", "content": f"Repeated {tool}({args}) returned []. Next action?"}], max_tokens=30,
                mock_fn=lambda m, _t: LLMResponse("Ask user for exact email or user_id.", estimate_messages_tokens(m), 0, 8, 12.0),
            )
            print(f"  Nudge: {resp.text}")
            break
        print(f"Step {step}: Executed {tool}({args}) -> []")


if __name__ == "__main__":
    main()
