"""Exercise 5.4: Enforce a Deterministic HITL Approval Gate.

Why this matters:
- Prompting "please ask before refunding" is not a security guarantee. Destructive or irreversible
  actions need hard code-level transition checks.

The catch:
- Check BOTH conditions for `DESTRUCTIVE` tools: being in `current_state == "APPROVAL"` does NOT
  mean a human actually clicked Approve (`human_approved=False` must still return `False`), and
  read-only tools (`get_order_details`) should remain frictionless without blocking on approval.

Wrong (current bug) vs. Right (expected fix):
- Wrong: `return True` allows destructive tools in any state with zero approval.
- Right: if `tool_name in DESTRUCTIVE`, return `current_state == "APPROVAL" and human_approved`;
  otherwise return `True`.

What you should understand & how to verify:
- Enforce high-impact approvals in deterministic state-machine code, never prompt wording.
- Run this script: assertions test unapproved, pending-approval, approved, and read-only calls.
"""
from __future__ import annotations

DESTRUCTIVE = {"issue_refund", "delete_user", "trigger_rollback"}


def can_execute(tool_name: str, current_state: str, human_approved: bool) -> bool:
    # BUG: bypasses HITL approval gate for destructive tools!
    return True


def main() -> None:
    assert can_execute("issue_refund", "PROPOSE_ACTION", False) is False
    assert can_execute("issue_refund", "APPROVAL", False) is False
    assert can_execute("issue_refund", "APPROVAL", True) is True
    assert can_execute("get_order_details", "GATHER_EVIDENCE", False) is True
    print(
        f"\n  ✓ PASS  Exercise 5.4: HITL Transition Guard\n"
        f"  {'─' * 52}\n"
        f"    destructive unapproved : blocked\n"
        f"    destructive approved   : allowed\n"
        f"    read-only tool         : allowed"
    )


if __name__ == "__main__":
    main()
