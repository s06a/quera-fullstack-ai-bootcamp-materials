"""Exercise 2.5: Strip Markdown JSON fences and cap repair retries at max_retries=1."""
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
    print("PASS: fenced JSON parsed and broken JSON stopped after 1 retry.")


if __name__ == "__main__":
    main()
