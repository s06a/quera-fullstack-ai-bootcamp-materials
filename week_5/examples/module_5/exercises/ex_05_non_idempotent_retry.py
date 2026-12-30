"""Exercise 5.5: Prevent Duplicate Side Effects with an Idempotency Ledger.

Why this matters:
- Network timeouts, webhook replays, and worker crashes right after calling a payment API routinely
  trigger retries—without idempotency, retries double-charge customers.

The catch:
- Check membership (`if idempotency_key in ledger:`), NOT truthiness (`if ledger.get(key):`), so a
  legitimately falsy stored result (`False`, `0`, `None`) is still replayed instead of re-executing
  `fn()`. In production, back this ledger with a transactional database.

Wrong (current bug) vs. Right (expected fix):
- Wrong: ignoring `ledger` and invoking `fn()` on every call.
- Right: returning `ledger[idempotency_key]` if present; otherwise running `fn()`, storing its
  result under `idempotency_key`, and returning it.

What you should understand & how to verify:
- Side-effecting agent steps must be safe to replay across retries and restarts.
- Run this script: the assertion checks `charges == 1` and identical results across both calls.
"""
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
    print(
        f"\n  ✓ PASS  Exercise 5.5: Idempotency Ledger\n"
        f"  {'─' * 52}\n"
        f"    charges  : {charges}\n"
        f"    replayed : {r1 == r2} ({r1})"
    )


if __name__ == "__main__":
    main()
