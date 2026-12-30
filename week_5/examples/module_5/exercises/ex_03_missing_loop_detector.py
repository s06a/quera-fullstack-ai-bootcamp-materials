"""Exercise 5.3: Enforce a Step Cap & Duplicate-Call Loop Detector.

Why this matters:
- An unguarded agent loop can burn thousands of API calls retrying the same failing query or
  wandering through dozens of unproductive tool calls.

The catch:
- You need BOTH guards working together: a duplicate detector alone won't stop 10 *different*
  wandering calls (`i=0..9`), and a step cap alone wastes budget running the exact same failing
  call repeatedly. Also serialize `args` with `sort_keys=True` so dict key order cannot bypass the
  signature check.

Wrong (current bug) vs. Right (expected fix):
- Wrong: executing every item in `planned_calls` blindly.
- Right: canonicalizing `(tool, sorted_args)` signatures to reject repeats past `max_repeats`, and
  stopping once `len(executed) >= max_steps`.

What you should understand & how to verify:
- Wrap probabilistic agent choices inside deterministic execution budgets and loop guards.
- Run this script: assertions verify 8 duplicates stop at <= 2 and 10 varied calls stop at <= 5.
"""
from __future__ import annotations


def run_agent(planned_calls: list[tuple[str, dict]], max_steps: int = 5, max_repeats: int = 2) -> list[str]:
    # BUG: no step cap or duplicate-call detector!
    return [f"{t}:{a}" for t, a in planned_calls]


def main() -> None:
    dup = run_agent([("search_users", {"name": "J. Doe"})] * 8, max_steps=5, max_repeats=2)
    varied = run_agent([("search_users", {"i": i}) for i in range(10)], max_steps=5, max_repeats=2)
    assert len(dup) <= 2, f"FAIL: duplicate ran {len(dup)} times!"
    assert len(varied) <= 5, f"FAIL: exceeded max_steps ({len(varied)} > 5)!"
    print(
        f"\n  ✓ PASS  Exercise 5.3: Loop Detector & Step Cap\n"
        f"  {'─' * 52}\n"
        f"    duplicate_8x : stopped at {len(dup)} (max_repeats=2)\n"
        f"    varied_10x   : stopped at {len(varied)} (max_steps=5)"
    )


if __name__ == "__main__":
    main()
