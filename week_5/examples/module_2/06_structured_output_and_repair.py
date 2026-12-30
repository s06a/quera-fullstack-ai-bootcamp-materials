"""Module 2 Demo 6: Evidence-First Structured JSON & Bounded Repair.

Why this matters:
- Downstream code relies on valid, closed-set fields (`billing_error`, `high`) instead of drifting
  free text (`"HIGH"`, `"sev1"`, `"Billing Issue"`), and needs a safe fallback when truncation or
  Markdown fences break parsing.

The catch:
- Two classic misunderstandings:
  1. Structured JSON guarantees SYNTAX (parseable types/enums), NOT TRUTH—values can still be wrong.
  2. Field order changes accuracy! Because generation runs left-to-right, placing `category` first
     forces the model to commit before reading its own evidence and reasoning.

Wrong vs. Right:
- Wrong: decision enum first, open-ended strings, no fence stripping, or infinite repair retries.
- Right: `evidence_quote` and `reasoning` before closed enums, `strip_json_fences()`, validation,
  and at most 1 bounded repair retry that passes back the exact error.

What this demo does & what to look for:
- Prints `Retries=0` on a clean run (or `1` if repair triggered) and validated JSON—remember to
  emit a metric whenever fallback repair fires so silent regressions stay visible.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_json, print_kv, print_section, strip_json_fences

CATS, SEVS = {"billing_error", "bug", "feature_request", "other"}, {"low", "medium", "high"}


def validate(obj: dict) -> dict:
    for k in ("evidence_quote", "reasoning", "category", "severity"):
        if not isinstance(obj.get(k), str):
            raise ValueError(f"Bad field: {k}")
    if obj["category"] not in CATS or obj["severity"] not in SEVS:
        raise ValueError(f"Invalid enum value: category={obj['category']}, severity={obj['severity']}")
    return obj


def main() -> None:
    print_banner("Evidence-First Schema & Bounded Repair")
    prompt = (
        "Return raw JSON only (no Markdown fences) with keys in this exact order: "
        "evidence_quote (str), reasoning (str), "
        f"category (one of {sorted(CATS)}), severity (one of {sorted(SEVS)}).\n"
        "Ticket: charged twice on INV-402"
    )
    resp = call_llm([{"role": "user", "content": prompt}], max_tokens=120)
    try:
        parsed, retries = validate(json.loads(strip_json_fences(resp.text))), 0
    except (json.JSONDecodeError, ValueError) as err:
        fix_prompt = (
            f"Fix this JSON to satisfy the error ({err}). Return raw JSON only with "
            f"keys evidence_quote, reasoning, category in {sorted(CATS)}, severity in {sorted(SEVS)}:\n{resp.text}"
        )
        fixed = call_llm([{"role": "user", "content": fix_prompt}], max_tokens=120)
        parsed, retries = validate(json.loads(strip_json_fences(fixed.text))), 1
    print_section("Validation Result")
    print_kv("Schema", format_status(True, "VALID"))
    print_kv("Repair retries", retries)
    print_json("Parsed JSON", parsed)


if __name__ == "__main__":
    main()
