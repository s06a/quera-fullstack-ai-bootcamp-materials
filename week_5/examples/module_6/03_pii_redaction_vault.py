"""Module 6 Demo 3: Reversible PII Pseudonymization Before Ingress & Logs.

Why this matters:
- Sending raw customer emails, SSNs, or keys into third-party LLM APIs and observability traces
  creates compliance, breach, and audit exposure.

The catch:
- Two practical caveats to remember:
  1. Regex only catches structured patterns like emails—production DLP pipelines pair regex with
     NER/DLP classifiers for names, addresses, and free text.
  2. Never leak `vault` into prompts or logs, and instruct the model to preserve placeholder tokens
     (`[EMAIL_1]`) verbatim so `restore()` can match and substitute them back reliably.

Wrong vs. Right:
- Wrong: logging and sending raw `sarah.kim@acme.com` directly to the LLM provider.
- Right: pseudonymizing ingress text into `[EMAIL_1]` backed by a local `vault`, logging only the
  redacted form, and restoring real values solely for authorized UI rendering.

What this demo does & what to look for:
- Compare the `Sent/Logged (safe)` line (zero raw email) with the `Restored for UI` line (natural
  reply containing the real email again).
"""
from __future__ import annotations

import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_json, print_section

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def redact_emails(text: str, vault: dict[str, str]) -> str:
    def _rep(m: re.Match) -> str:
        tok = f"[EMAIL_{len(vault) + 1}]"
        vault[tok] = m.group(0)
        return tok
    return EMAIL_RE.sub(_rep, text)


def restore(text: str, vault: dict[str, str]) -> str:
    for tok, real in vault.items():
        text = text.replace(tok, real)
    return text


def main() -> None:
    print_banner("Reversible PII Redaction Vault")
    vault: dict[str, str] = {}
    safe = redact_emails("Email invoice #402 to sarah.kim@acme.com.", vault)
    resp = call_llm(
        [{"role": "user", "content": f"Confirm in 1 sentence keeping placeholder tokens verbatim: {safe}"}],
        max_tokens=40,
    )
    print_section("Ingress Redaction & Local Vault")
    print_block("Sent / Logged (safe)", safe)
    print_json("Local Vault (never sent/logged)", vault)
    print_section("Model Reply")
    print_block("Redacted (safe to log)", resp.text)
    print_block("Restored for Authorized UI", restore(resp.text, vault))


if __name__ == "__main__":
    main()
