"""Exercise 4.4: Preserve Pinned Invariants Verbatim Across Compaction.

Why this matters:
- Over long sessions, lossy summarization quietly erodes exact constraints—turning `"Do NOT edit
  auth.py"` into `"edit carefully"` or dropping hard latency targets and ticket IDs.

The catch:
- Store a *copy* (`list(pinned_invariants)`) inside `state["pinned"]` rather than sharing the
  caller's mutable list or rewriting rules through an LLM summarizer.

Wrong (current bug) vs. Right (expected fix):
- Wrong: returning `"pinned": []` and hoping vague prose captures constraints.
- Right: storing `list(pinned_invariants)` verbatim in `state["pinned"]` alongside the summary.

What you should understand & how to verify:
- Critical rules, negations, IDs, and numeric limits belong in read-only pinned registers—never
  inside free-form summaries.
- Run this script: the assertion checks that every exact invariant survives unchanged.
"""
from __future__ import annotations


def compact_state(pinned_invariants: list[str], raw_turns: list[str]) -> dict:
    # BUG: loses exact negations, filenames, and numbers in prose summary!
    return {"pinned": [], "summary": "Should be fast and edit code carefully."}


def main() -> None:
    inv = ["Do NOT edit auth.py", "Keep p95 latency under 150ms", "Ticket: INC-409"]
    state = compact_state(inv, ["t1", "t2"])
    assert all(i in state["pinned"] for i in inv), f"FAIL: lost invariants: {state['pinned']}"
    print(
        f"\n  ✓ PASS  Exercise 4.4: Verbatim Pinned Invariants\n"
        f"  {'─' * 52}\n"
        f"    preserved : {len(state['pinned'])}/{len(inv)}\n"
        + "\n".join(f"      • {item}" for item in state["pinned"])
    )


if __name__ == "__main__":
    main()
