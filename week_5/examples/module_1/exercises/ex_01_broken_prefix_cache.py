"""Exercise 1.1: Fix a Broken KV Prefix Cache Layout.

Why this matters:
- Putting a single changing value at the top of the system prompt silently drops provider KV-cache
  hit rates to 0%, multiplying both TTFT latency and input token spend across every request.

The catch:
- Prefix caching matches strictly from token #1. Even though `STATIC_POLICY` is identical across
  both calls, starting the string with `req=... time=... user=...` breaks the cache for the
  entire prompt that follows. Also do not just delete the metadata—it still needs to reach the
  model in the user turn!

Wrong (current bug) vs. Right (expected fix):
- Wrong: `system` contains `req={request_id} time={now_iso} user={user_id}` above `STATIC_POLICY`.
- Right: `system` contains only `STATIC_POLICY`, and the volatile metadata moves into the `user`
  message alongside `query`.

What you should understand & how to verify:
- Static/shared content must always precede mutable per-request data.
- Run this script: assertions verify `shared_prefix_chars()` covers all of `STATIC_POLICY` while
  keeping `usr_1` and `req_a` in `m1[1]["content"]` until you see `PASS:`.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from llm_client import shared_prefix_chars

STATIC_POLICY = "You are a billing support agent.\n" + ("Follow security rules strictly. " * 20)


def build_messages(user_id: str, now_iso: str, request_id: str, query: str) -> list[dict[str, str]]:
    # BUG: volatile fields sit at the top of the system prompt!
    return [
        {"role": "system", "content": f"req={request_id} time={now_iso} user={user_id}\n\n{STATIC_POLICY}"},
        {"role": "user", "content": query},
    ]


def main() -> None:
    m1 = build_messages("usr_1", "2026-12-29T10:00:01Z", "req_a", "Reset password")
    m2 = build_messages("usr_2", "2026-12-29T10:00:05Z", "req_b", "Export invoice")
    common = shared_prefix_chars(m1[0]["content"], m2[0]["content"])
    assert common >= len(STATIC_POLICY), f"FAIL: shared prefix={common} chars (expected >= {len(STATIC_POLICY)})."
    assert "usr_1" in m1[1]["content"] and "req_a" in m1[1]["content"], "FAIL: keep metadata in user message."
    print(
        f"\n  ✓ PASS  Exercise 1.1: Prefix KV-Cache Layout\n"
        f"  {'─' * 52}\n"
        f"    shared_prefix : {common} chars (policy={len(STATIC_POLICY)})\n"
        f"    metadata      : moved to user turn"
    )


if __name__ == "__main__":
    main()
