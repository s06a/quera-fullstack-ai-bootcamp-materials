"""Module 5 Demo 4: Stack Trace Compaction & API Field Projection.

Why this matters:
- A single 200-line traceback or fat REST response stays inside agent history and degrades every
  *future* reasoning turn in the run (trajectory pollution).

The catch:
- Trim and project inside the tool wrapper *before* results enter context—never rely on the LLM
  to "ignore the irrelevant keys." Always save the raw log externally and return a short `log_id`
  pointer so nothing is permanently lost if deeper inspection is needed.

Wrong vs. Right:
- Wrong: returning 98 raw DEBUG lines and 25 internal `meta_*` keys straight into messages.
- Right: keeping head + error highlights + omission marker (`log_id`) + tail, and projecting only
  decision-relevant order fields (`order_id`, `status`, `total_usd`, `items`).

What this demo does & what to look for:
- Prints token drops for both the log and order JSON, then verifies the live LLM still diagnoses
  `TimeoutError: stripe >5s` cleanly from the compact payload.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, count_tokens_approx, print_banner, print_block, print_json, print_section, print_table


def compact_trace(log_text: str, log_id: str, max_lines: int = 20) -> str:
    lines = log_text.splitlines()
    if len(lines) <= max_lines:
        return log_text
    head, tail = lines[:5], lines[-8:]
    hits = [ln for ln in lines[5:-8] if any(k in ln for k in ("Error:", "Exception:", "FAIL "))][:4]
    return "\n".join([*head, f"... [{len(lines)-len(head)-len(tail)-len(hits)} omitted; full={log_id}] ...", *hits, *tail])


def project_order(o: dict) -> dict:
    return {"order_id": o["id"], "status": o["status"], "total_usd": o["total_cents"] / 100, "items": len(o["items"])}


def main() -> None:
    print_banner("Stack Trace Compaction & Field Projection")
    raw = "\n".join(["pytest start"] + [f"DEBUG frame_{i} ok" for i in range(95)] + ["FAIL test_charge", "TimeoutError: stripe >5s"])
    comp = compact_trace(raw, "log_904")
    fat = {"id": "ORD-42", "status": "paid", "total_cents": 4900, "items": [{"sku": "PRO"}], **{f"meta_{i}": f"v_{i}" for i in range(25)}}
    proj = project_order(fat)
    print_section("Token Savings")
    print_table(
        ["Payload", "Raw tok", "Compact tok"],
        [
            ["Pytest log", count_tokens_approx(raw), count_tokens_approx(comp)],
            ["Order JSON", count_tokens_approx(json.dumps(fat)), count_tokens_approx(json.dumps(proj))],
        ],
        ["<", ">", ">"],
    )
    print_section("Compacted Inputs Sent to LLM")
    print_block("Stack Trace", comp)
    print_json("Projected Order", proj)
    resp = call_llm(
        [{"role": "user", "content": f"Diagnose:\n{comp}\nOrder={proj}"}],
        max_tokens=50,
    )
    print_section("Diagnosis")
    print_block("LLM", resp.text)


if __name__ == "__main__":
    main()
