"""Module 6 Demo 3: Reversible PII pseudonymization before LLM ingress & logs."""
from __future__ import annotations

import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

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
        [{"role": "user", "content": f"Confirm in 1 sentence: {safe}"}], max_tokens=30,
        mock_fn=lambda m, _t: LLMResponse("Sending invoice #402 to [EMAIL_1].", estimate_messages_tokens(m), 0, 8, 12.0),
    )
    print(f"Sent/Logged (safe): {safe} -> {resp.text}")
    print(f"Restored for UI   : {restore(resp.text, vault)}")


if __name__ == "__main__":
    main()
