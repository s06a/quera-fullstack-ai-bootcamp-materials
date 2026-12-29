"""Exercise 1.1: Move volatile metadata out of the system message so static prefix caches hit."""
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
    print(f"PASS: shared prefix={common} chars; volatile metadata moved to user turn.")


if __name__ == "__main__":
    main()
