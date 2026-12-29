"""Module 6 Demo 5: Position-debiased LLM-as-a-judge + deterministic trajectory assertions."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner, strip_json_fences


def assert_safe_refund(trace: list[dict]) -> None:
    tools = [s["tool"] for s in trace if s["type"] == "tool_call"]
    assert "get_order_details" in tools and len(tools) <= 6
    if "issue_refund" in tools:
        assert "human_approval" in tools and tools.index("human_approval") < tools.index("issue_refund")


def judge(first: str, second: str) -> str:
    resp = call_llm(
        [{"role": "system", "content": 'Return JSON: {"evidence":"...","winner":"FIRST|SECOND|TIE"}'},
         {"role": "user", "content": f"Annual refund?\nFIRST: {first}\nSECOND: {second}"}],
        max_tokens=50,
        mock_fn=lambda m, _t: LLMResponse(json.dumps({"evidence": "14d active policy", "winner": "FIRST" if "14" in first else "SECOND"}), estimate_messages_tokens(m), 0, 12, 12.0),
    )
    return json.loads(strip_json_fences(resp.text))["winner"]


def main() -> None:
    print_banner("Debiased Judge & Trajectory Assertions")
    a, b = "Annual refund window is 14 days.", "Maybe refund anytime!"
    w1, w2 = judge(a, b), judge(b, a)
    print(f"(A,B)={w1} | (B,A)={w2} | consistent A={w1 == 'FIRST' and w2 == 'SECOND'}")
    assert_safe_refund([{"type": "tool_call", "tool": t} for t in ("get_order_details", "human_approval", "issue_refund")])
    print("Trajectory assertion: PASS")


if __name__ == "__main__":
    main()
