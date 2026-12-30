"""Exercise 2.5: Strip Markdown Code Fences & Bound JSON Repair Retries.

Why this matters:
- Even well-prompted models wrap JSON in triple-backtick code fences or truncate output under
  `max_tokens`. Unbounded retry loops hang workers and burn unbounded token spend.

The catch:
- Calling `strip_json_fences()` only on the initial raw string misses the case where `repair_fn`
  itself returns fenced JSON—strip on every candidate before `json.loads()`. And cap retries
  strictly (`attempt <= max_retries`, so `max_retries=1` makes at most 1 call to `repair_fn`).

Wrong (current bug) vs. Right (expected fix):
- Wrong: no fence stripping and an infinite `while True` retry loop.
- Right: strip fences before every parse, retry at most `max_retries` times, and raise `ValueError`
  if parsing still fails once retries are exhausted.

What you should understand & how to verify:
- Deterministic cleanup (fence stripping) is free; LLM repair calls must always be bounded.
- Run this script: a stub callback verifies fenced JSON takes 0 retries and broken JSON stops
  with `ValueError` after exactly 1 retry.
"""
from __future__ import annotations

import json, sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from llm_client import strip_json_fences


def parse_with_repair(raw: str, repair_fn: Callable[[str, str], str], max_retries: int = 1) -> dict:
    # BUG: skips strip_json_fences() and retries forever!
    candidate = raw
    while True:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as err:
            candidate = repair_fn(candidate, str(err))


def main() -> None:
    calls, fence = 0, "`" * 3
    def bad(_r: str, _e: str) -> str:
        nonlocal calls; calls += 1; return "{bad"
    assert parse_with_repair(f'{fence}json\n{{"ok": true}}\n{fence}', bad, 1) == {"ok": True} and calls == 0
    try:
        parse_with_repair("{bad", bad, 1)
        raise AssertionError("FAIL: expected ValueError")
    except ValueError:
        pass
    assert calls == 1, f"FAIL: expected 1 retry, got {calls}"
    print(
        f"\n  ✓ PASS  Exercise 2.5: Bounded JSON Repair\n"
        f"  {'─' * 52}\n"
        f"    fenced_json : parsed (0 retries)\n"
        f"    broken_json : raised ValueError after {calls} retry"
    )


if __name__ == "__main__":
    main()
