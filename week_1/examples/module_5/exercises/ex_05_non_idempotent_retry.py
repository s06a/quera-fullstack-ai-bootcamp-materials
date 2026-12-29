"""Exercise 5.5: Replay cached result from ledger when idempotency_key was already executed."""
from __future__ import annotations

from typing import Any, Callable


def execute_with_ledger(ledger: dict[str, Any], idempotency_key: str, fn: Callable[[], Any]) -> Any:
    # BUG: ignores ledger and executes fn() on every retry!
    return fn()


def main() -> None:
    ledger: dict[str, Any] = {}
    charges = 0

    def charge() -> dict:
        nonlocal charges; charges += 1
        return {"status": "charged", "attempt": charges}

    r1 = execute_with_ledger(ledger, "run_9:step_3:charge", charge)
    r2 = execute_with_ledger(ledger, "run_9:step_3:charge", charge)
    assert charges == 1 and r1 == r2, f"FAIL: charged {charges} times ({r1} vs {r2})!"
    print("PASS: idempotency ledger prevented double charge.")


if __name__ == "__main__":
    main()
