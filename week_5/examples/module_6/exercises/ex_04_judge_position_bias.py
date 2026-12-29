"""Exercise 6.4: Evaluate both (a,b) and (b,a); return 'TIE' if the judge disagrees on swap."""
from __future__ import annotations

from typing import Callable


def debiased_winner(ans_a: str, ans_b: str, judge_fn: Callable[[str, str], str]) -> str:
    # BUG: only evaluates one ordering (vulnerable to position bias)!
    return "A" if judge_fn(ans_a, ans_b) == "FIRST" else "B"


def main() -> None:
    assert debiased_winner("A", "B", lambda _x, _y: "FIRST") == "TIE", "FAIL: missed position bias!"
    consistent = lambda x, y: "FIRST" if "14d" in x else ("SECOND" if "14d" in y else "TIE")
    assert debiased_winner("30d", "14d", consistent) == "B"
    assert debiased_winner("14d", "30d", consistent) == "A"
    print("PASS: position-swapped judge catches bias.")


if __name__ == "__main__":
    main()
