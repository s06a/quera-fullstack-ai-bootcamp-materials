"""Exercise 5.1: Return error_class='fix_input', received args, and an actionable 90-day hint."""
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
    print(f"PASS: actionable error = {err}")


if __name__ == "__main__":
    main()
