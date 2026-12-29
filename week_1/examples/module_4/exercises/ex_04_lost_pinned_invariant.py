"""Exercise 4.4: Preserve pinned invariants verbatim inside state['pinned']."""
from __future__ import annotations


def compact_state(pinned_invariants: list[str], raw_turns: list[str]) -> dict:
    # BUG: loses exact negations, filenames, and numbers in prose summary!
    return {"pinned": [], "summary": "Should be fast and edit code carefully."}


def main() -> None:
    inv = ["Do NOT edit auth.py", "Keep p95 latency under 150ms", "Ticket: INC-409"]
    state = compact_state(inv, ["t1", "t2"])
    assert all(i in state["pinned"] for i in inv), f"FAIL: lost invariants: {state['pinned']}"
    print(f"PASS: preserved {len(inv)} pinned invariants verbatim.")


if __name__ == "__main__":
    main()
