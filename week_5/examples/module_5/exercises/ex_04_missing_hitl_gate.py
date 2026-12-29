"""Exercise 5.4: Require current_state=='APPROVAL' and human_approved=True for destructive tools."""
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
    print("PASS: HITL transition guard enforced.")


if __name__ == "__main__":
    main()
