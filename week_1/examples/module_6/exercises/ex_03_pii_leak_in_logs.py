"""Exercise 6.3: Replace raw emails with [EMAIL_N] tokens and store originals in vault."""
from __future__ import annotations

import re

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def redact_emails(text: str, vault: dict[str, str]) -> str:
    # BUG: leaves raw PII exposed!
    return text


def main() -> None:
    vault: dict[str, str] = {}
    safe = redact_emails("Contact alice@acme.com or bob@beta.io.", vault)
    assert "alice@acme.com" not in safe and "bob@beta.io" not in safe
    assert "[EMAIL_1]" in safe and "[EMAIL_2]" in safe
    assert set(vault.values()) == {"alice@acme.com", "bob@beta.io"}
    print(f"PASS: redacted={safe!r}")


if __name__ == "__main__":
    main()
