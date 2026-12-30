"""Module 5 Demo 2: Actionable, Recovery-Teaching Tool Errors.

Why this matters:
- In agent loops, bad arguments and validation errors happen constantly. Opaque errors force the
  agent to guess blindly, burn step budgets, and fall into infinite retry loops.

The catch:
- An LLM cannot inspect your server logs or source code—its *only* recovery signal is the error
  JSON returned into context. Also classify errors explicitly (`fix_input`, `retryable`, or
  `stop_escalate`) so the agent knows whether to change arguments, retry, or ask for help.

Wrong vs. Right:
- Wrong (`OPAQUE`): `{"error": "Invalid query"}` gives zero hint about what failed or how to fix it.
- Right (`ACTIONABLE`): echoes `received` args, explains the 90-day rule, sets `error_class`, and
  provides a concrete recovery `hint`.

What this demo does & what to look for:
- Feeds both errors to the live LLM asking for the exact next call—compare how `OPAQUE` forces
  guessing while `ACTIONABLE` yields a valid corrected date range immediately.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_json, print_section


def query_logs(start_date: str, end_date: str, *, actionable: bool) -> dict:
    if not actionable:
        return {"error": "Invalid query"}
    return {
        "error": "INVALID_DATE_RANGE", "error_class": "fix_input",
        "message": "start_date must be YYYY-MM-DD and at most 90 days before end_date.",
        "received": {"start_date": start_date, "end_date": end_date},
        "hint": "Retry with start_date >= '2026-09-30' for end_date='2026-12-29'.",
    }


def main() -> None:
    print_banner("Recovery-Teaching Tool Errors")
    for label, actionable in [("OPAQUE", False), ("ACTIONABLE", True)]:
        err = query_logs("2025-01-01", "2026-12-29", actionable=actionable)
        resp = call_llm(
            [{"role": "system", "content": "State the next exact tool call to recover."},
             {"role": "user", "content": f"Error JSON: {json.dumps(err)}"}],
            max_tokens=60,
        )
        print_section(label)
        print_json("Returned Tool Error", err)
        print_block("LLM Next Call", resp.text)


if __name__ == "__main__":
    main()
