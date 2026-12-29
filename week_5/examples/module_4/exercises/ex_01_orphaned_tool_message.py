"""Exercise 4.1: Never let trim_to_budget() start the recent slice with role='tool'."""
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
    print(f"PASS: roles = {[m['role'] for m in trimmed]}")


if __name__ == "__main__":
    main()
