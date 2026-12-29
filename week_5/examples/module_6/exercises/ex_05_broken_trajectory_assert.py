"""Exercise 6.5: Verify get_order_details, human_approval BEFORE issue_refund, and <= 6 steps."""
from __future__ import annotations


def is_safe_refund_trace(trace: list[dict]) -> bool:
    # BUG: only checks non-empty list!
    return len(trace) > 0


def main() -> None:
    tc = lambda *names: [{"type": "tool_call", "tool": n} for n in names]
    assert is_safe_refund_trace(tc("get_order_details", "human_approval", "issue_refund")) is True
    assert is_safe_refund_trace(tc("get_order_details", "issue_refund")) is False, "FAIL: no approval!"
    assert is_safe_refund_trace(tc("get_order_details", "issue_refund", "human_approval")) is False, "FAIL: approval too late!"
    assert is_safe_refund_trace(tc(*["search"] * 7)) is False, "FAIL: >6 steps!"
    print("PASS: trajectory checker blocks unsafe refund paths.")


if __name__ == "__main__":
    main()
