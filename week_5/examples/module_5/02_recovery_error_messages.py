"""Module 5 Demo 2: Actionable, recovery-teaching tool errors vs. opaque 500s."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner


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
    for label, actionable, mock_txt in [
        ("OPAQUE", False, "Not sure what failed; maybe retry?"),
        ("ACTIONABLE", True, "Retry query_logs with start_date='2026-09-30', end_date='2026-12-29'."),
    ]:
        err = query_logs("2025-01-01", "2026-12-29", actionable=actionable)
        resp = call_llm(
            [{"role": "system", "content": "State the next exact tool call to recover."},
             {"role": "user", "content": f"Error JSON: {json.dumps(err)}"}],
            max_tokens=50, mock_fn=lambda m, _t, txt=mock_txt: LLMResponse(txt, estimate_messages_tokens(m), 0, 12, 13.0),
        )
        print(f"{label:<10} | {resp.text}")


if __name__ == "__main__":
    main()
