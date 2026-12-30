"""Exercise 6.4: Debias an LLM-as-a-Judge Comparison by Swapping Order.

Why this matters:
- Pairwise LLM judges frequently prefer whichever answer appears `FIRST` (position bias). Using a
  single ordering silently crowns the wrong prompt or model during A/B evals.

The catch:
- Notice the flipped labels on the second call `judge_fn(ans_b, ans_a)`: `ans_a` is now `SECOND`,
  so `A` wins consistently ONLY when call 1 returns `"FIRST"` AND call 2 returns `"SECOND"`. Any
  disagreement (e.g., always returning `"FIRST"`) must collapse to `"TIE"` instead of picking a
  bogus winner!

Wrong (current bug) vs. Right (expected fix):
- Wrong: evaluating only `judge_fn(ans_a, ans_b)` (and even treating `"TIE"` as `"B"`!).
- Right: calling both `(ans_a, ans_b)` and `(ans_b, ans_a)`; returning `"A"` for `("FIRST", "SECOND")`,
  `"B"` for `("SECOND", "FIRST")`, and `"TIE"` otherwise.

What you should understand & how to verify:
- Always neutralize position bias before trusting pairwise LLM judge scores.
- Run this script: assertions confirm a position-biased judge yields `"TIE"` while a consistent
  judge picks the right answer regardless of argument order.
"""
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
    print(
        f"\n  ✓ PASS  Exercise 6.4: Position-Debiased Judge\n"
        f"  {'─' * 52}\n"
        f"    biased judge     : TIE (caught bias)\n"
        f"    consistent judge : picks 14d in both orders"
    )


if __name__ == "__main__":
    main()
