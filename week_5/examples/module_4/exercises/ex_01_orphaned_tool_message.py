"""Exercise 4.1: Prevent Orphaned `tool` Messages When Trimming History.

Why this matters:
- LLM APIs enforce strict tool-call pairing: a `role="tool"` message without its preceding
  assistant `tool_calls` message causes hard HTTP 400 crashes in production chat/agent loops.

The catch:
- Look closely at `history[-2:]` when `max_recent=2`: it keeps `tool("status=paid")` and the final
  assistant message while slicing off the assistant `tool_calls` message right before it! Use a
  `while` loop (not just `if`) because a single assistant turn can trigger multiple consecutive
  `tool` messages.

Wrong (current bug) vs. Right (expected fix):
- Wrong: returning `[*pinned, *recent]` immediately after slicing `messages[-max_recent:]`.
- Right: dropping leading `role == "tool"` messages (`while recent and recent[0].get("role") == "tool":`)
  before combining with `pinned`.

What you should understand & how to verify:
- Sliding-window trimming must respect atomic message pairs, not just raw message counts.
- Run this script: the assertion checks that the first non-pinned message is not `role == "tool"`.
"""
from __future__ import annotations


def trim_to_budget(messages: list[dict], pinned: list[dict], max_recent: int) -> list[dict]:
    # BUG: slicing [-max_recent:] can orphan a 'tool' reply without its assistant tool_call!
    recent = messages[-max_recent:] if max_recent > 0 else []
    return [*pinned, *recent]


def main() -> None:
    history = [
        {"role": "user", "content": "Check order"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c1"}]},
        {"role": "tool", "content": "status=paid"},
        {"role": "assistant", "content": "Order is paid."},
    ]
    trimmed = trim_to_budget(history, [{"role": "system", "content": "Helper"}], max_recent=2)
    assert trimmed[1]["role"] != "tool", f"FAIL: orphaned tool message: {trimmed}"
    print(
        f"\n  ✓ PASS  Exercise 4.1: Orphaned Tool Message Guard\n"
        f"  {'─' * 52}\n"
        f"    trimmed_roles : {[m['role'] for m in trimmed]}"
    )


if __name__ == "__main__":
    main()
