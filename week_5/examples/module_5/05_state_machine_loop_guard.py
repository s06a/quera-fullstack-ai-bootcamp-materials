"""Module 5 Demo 5: Step-Bounded Agent Loop Guard.

Why this matters:
- Without deterministic guards, an agent facing empty search results or flaky validation happily
  repeats the exact same tool call until it hits billing limits or times out.

The catch:
- Notice `json.dumps(args, sort_keys=True)`: without sorting keys, `{"a": 1, "b": 2}` and
  `{"b": 2, "a": 1}` look like different strings and slip straight past a naive duplicate detector.

Wrong vs. Right:
- Wrong: an unbounded `while not done:` loop relying on the LLM to notice it is stuck.
- Right: canonicalizing `(tool, sorted_args)` signatures, capping repeats (`max_repeats=2`), and
  transitioning to a recovery state (`ASK_USER`) with a targeted nudge.

What this demo does & what to look for:
- Executes `search_users` twice, intercepts the 3rd identical call before execution, and asks the
  live LLM for the best next action instead of spinning forever.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_block, print_section, print_table


def is_loop(seen: dict[str, int], tool: str, args: dict, max_repeats: int = 2) -> bool:
    sig = f"{tool}:{json.dumps(args, sort_keys=True)}"
    seen[sig] = seen.get(sig, 0) + 1
    return seen[sig] > max_repeats


def main() -> None:
    print_banner("State Machine & Duplicate-Call Loop Guard")
    seen: dict[str, int] = {}
    calls = [("search_users", {"name": "J. Doe"})] * 3 + [("ask_user", {"q": "Exact email?"})]
    rows = []
    nudge = None
    for step, (tool, args) in enumerate(calls, 1):
        if is_loop(seen, tool, args, max_repeats=2):
            rows.append([step, f"{tool}({args})", format_status(False, "", "LOOP"), "switch -> ASK_USER"])
            resp = call_llm(
                [{"role": "user", "content": f"Repeated {tool}({args}) returned []. Next action?"}],
                max_tokens=40,
            )
            nudge = resp.text
            break
        rows.append([step, f"{tool}({args})", format_status(True, "EXEC"), "[]"])
    print_section("Execution Trace")
    print_table(["Step", "Tool Call", "Status", "Result"], rows, [">", "<", "<", "<"])
    if nudge is not None:
        print_section("Recovery Nudge")
        print_block("LLM", nudge)


if __name__ == "__main__":
    main()
