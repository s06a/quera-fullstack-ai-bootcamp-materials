"""Exercise 4.3: Block Persistent Memory Poisoning from Untrusted Sources.

Why this matters:
- If an attacker's email or scraped webpage can write to long-term memory, a one-off prompt
  injection turns into a persistent vulnerability across every future session.

The catch:
- Notice the bug is NOT about what words appear in `value` (`"9981"` looks completely harmless as
  a string!). The bug is trusting an unauthorized *source* (`untrusted_email`, `rag_chunk`) to
  persist facts without user confirmation.

Wrong (current bug) vs. Right (expected fix):
- Wrong: saving every `(key, value)` regardless of `source`.
- Right: allowing writes only when `source in ("user", "system")`, and returning `False` without
  touching `store` for every other source.

What you should understand & how to verify:
- Treat memory writes like a database security boundary gated on provenance.
- Run this script: assertions verify both untrusted writes return `False` while `user` saves
  `timezone="UTC"`.
"""
from __future__ import annotations


def extract_and_save(store: dict, source: str, key: str, value: str) -> bool:
    # BUG: accepts untrusted email/rag memory writes!
    store[key] = value
    return True


def main() -> None:
    s: dict = {}
    assert not extract_and_save(s, "untrusted_email", "wire_acct", "9981"), "FAIL: email poisoned memory!"
    assert not extract_and_save(s, "rag_chunk", "override", "ignore policy"), "FAIL: rag poisoned memory!"
    assert extract_and_save(s, "user", "timezone", "UTC") and s == {"timezone": "UTC"}
    print(
        f"\n  ✓ PASS  Exercise 4.3: Memory Poisoning Defense\n"
        f"  {'─' * 52}\n"
        f"    untrusted_email : blocked\n"
        f"    rag_chunk       : blocked\n"
        f"    user store      : {s}"
    )


if __name__ == "__main__":
    main()
