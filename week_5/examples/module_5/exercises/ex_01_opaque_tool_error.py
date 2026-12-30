"""Exercise 5.1: Replace an Opaque Tool Error with a Recovery-Teaching Payload.

Why this matters:
- When a tool returns `{"error": "Bad input"}`, an LLM has no way to distinguish a malformed date
  from a range limit or server outage—so it guesses blindly and loops.

The catch:
- Good tool errors are UX written for the model: include what happened (`error_class="fix_input"`),
  echo the exact `received` arguments so the model spots its mistake, and give a concrete `hint`
  naming the valid constraint (90-day maximum).

Wrong (current bug) vs. Right (expected fix):
- Wrong: `return {"error": "Bad input"}`.
- Right: return a structured dict with `error_class="fix_input"`, `received={"start_date": ...,
  "end_date": ...}`, and an actionable `hint` referencing the 90-day limit.

What you should understand & how to verify:
- Every validation error sent to an agent should teach the exact next valid call.
- Run this script: assertions check `error_class`, `received["start_date"]`, and `"90"` in `hint`.
"""
from __future__ import annotations

from datetime import date


def validate_date_range(start_date: str, end_date: str) -> dict:
    s, e = date.fromisoformat(start_date), date.fromisoformat(end_date)
    if (e - s).days > 90 or s > e:
        # BUG: opaque error forces the LLM to guess and loop!
        return {"error": "Bad input"}
    return {"ok": True}


def main() -> None:
    err = validate_date_range("2025-01-01", "2026-12-29")
    assert err.get("error_class") == "fix_input", f"FAIL: missing error_class: {err}"
    assert err.get("received", {}).get("start_date") == "2025-01-01", f"FAIL: missing received: {err}"
    assert "90" in str(err.get("hint", "")), f"FAIL: missing 90-day recovery hint: {err}"
    print(
        f"\n  ✓ PASS  Exercise 5.1: Recovery-Teaching Tool Error\n"
        f"  {'─' * 52}\n"
        f"    error_class : {err.get('error_class')}\n"
        f"    received    : {err.get('received')}\n"
        f"    hint        : {err.get('hint')}"
    )


if __name__ == "__main__":
    main()
