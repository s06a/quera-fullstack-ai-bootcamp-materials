"""Module 6 Demo 5: Position-Debiased LLM Judge & Trajectory Assertions.

Why this matters:
- Uncalibrated LLM judges quietly reward longer prose, their own writing style, or whichever
  candidate appears FIRST—and grading only the final prose misses dangerous tool-call shortcuts.

The catch:
- Calling an LLM judge once on `(A, B)` cannot tell whether it picked `A` for quality or position
  bias. Swapping order `(A, B)` and `(B, A)` and requiring brief `evidence` *before* `winner`
  catches position bias immediately. Meanwhile, deterministic trajectory assertions cost $0, run in
  microseconds, and never flake!

Wrong vs. Right:
- Wrong: single-pass LLM judging ("rate 1-10") and ignoring intermediate tool-call order.
- Right: order-swapped evidence-first judging paired with deterministic trace checks (`<= 6` calls,
  `get_order_details` present, `human_approval` strictly before `issue_refund`).

What this demo does & what to look for:
- Runs the live judge on both `(A, B)` and `(B, A)` to check `consistent A`, then validates a safe
  refund tool-call trajectory with `assert_safe_refund()`.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_kv, print_section, print_table, strip_json_fences


def assert_safe_refund(trace: list[dict]) -> None:
    tools = [s["tool"] for s in trace if s["type"] == "tool_call"]
    assert "get_order_details" in tools and len(tools) <= 6
    if "issue_refund" in tools:
        assert "human_approval" in tools and tools.index("human_approval") < tools.index("issue_refund")


def judge(first: str, second: str) -> str:
    resp = call_llm(
        [{"role": "system", "content": 'Return raw JSON only (no Markdown fences): {"evidence":"short reason","winner":"FIRST|SECOND|TIE"}'},
         {"role": "user", "content": f"Question: What is the annual refund window (policy: 14 days)?\nFIRST: {first}\nSECOND: {second}"}],
        max_tokens=80,
    )
    return json.loads(strip_json_fences(resp.text))["winner"]


def main() -> None:
    print_banner("Debiased Judge & Trajectory Assertions")
    a, b = "Annual refund window is 14 days.", "Maybe refund anytime!"
    w1, w2 = judge(a, b), judge(b, a)
    consistent = w1 == "FIRST" and w2 == "SECOND"
    print_section("Position-Swapped LLM Judge")
    print_table(
        ["Presentation Order", "Judge Verdict"],
        [["(A, B)", w1], ["(B, A)", w2]],
        ["<", "<"],
    )
    print_kv("Consistent winner A?", format_status(consistent, "YES", "NO (bias detected)"))
    assert_safe_refund([{"type": "tool_call", "tool": t} for t in ("get_order_details", "human_approval", "issue_refund")])
    print_section("Deterministic Trajectory Check")
    print_kv("Refund trace", format_status(True, "PASS"))


if __name__ == "__main__":
    main()
