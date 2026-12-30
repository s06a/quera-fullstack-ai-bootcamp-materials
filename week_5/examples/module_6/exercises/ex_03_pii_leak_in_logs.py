"""Exercise 6.3: Pseudonymize Email PII with Reversible Vault Tokens.

Why this matters:
- Leaving raw emails unredacted leaks sensitive personal data into external LLM API calls, trace
  logs, and error alerts—even when the rest of your pipeline is locked down.

The catch:
- Simply deleting emails destroys entity identity ("contact `[EMAIL]` or `[EMAIL]`" loses which
  address is which!). Assigning unique sequential placeholders (`[EMAIL_1]`, `[EMAIL_2]`) inside
  `vault` keeps prompts safe AND preserves reversibility for authorized UI display.

Wrong (current bug) vs. Right (expected fix):
- Wrong: returning `text` unchanged with raw email addresses exposed.
- Right: using `EMAIL_RE.sub(...)` to substitute `[EMAIL_1]`, `[EMAIL_2]`, ... while recording
  `vault[token] = original_email`.

What you should understand & how to verify:
- Redact PII before ingress/logging, keeping the vault strictly inside your trusted app boundary.
- Run this script: assertions confirm raw emails disappear, numbered tokens appear, and `vault`
  captures both original emails.
"""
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
    print(
        f"\n  ✓ PASS  Exercise 6.3: Reversible PII Redaction\n"
        f"  {'─' * 52}\n"
        f"    redacted : {safe}\n"
        f"    vault    : {len(vault)} entries stored"
    )


if __name__ == "__main__":
    main()
