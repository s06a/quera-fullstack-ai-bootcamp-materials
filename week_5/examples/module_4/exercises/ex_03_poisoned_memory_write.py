"""Exercise 4.3: Allow memory writes only from trusted 'user' or 'system' sources."""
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
    print("PASS: untrusted memory poisoning blocked.")


if __name__ == "__main__":
    main()
