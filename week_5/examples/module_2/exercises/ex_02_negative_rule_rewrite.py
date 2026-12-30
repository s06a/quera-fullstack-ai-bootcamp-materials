"""Exercise 2.2: Rewrite Fragile Negative Rules into a Positive Contract.

Why this matters:
- Bloated "DON'T / NEVER" lists waste attention, prime forbidden tokens, and still leave the
  model unsure what exact format to emit when information is missing.

The catch:
- Saying `Do not mention AcmeCorp` literally inserts `AcmeCorp` into the prompt context. Positive
  contracts replace vague prohibitions with verifiable targets (exact word/sentence limit and an
  exact missing-evidence token).

Wrong (current bug) vs. Right (expected fix):
- Wrong: `"Don't be verbose. Never guess. Do not mention AcmeCorp."`
- Right: positive phrasing with a concrete length budget (`sentences` or `words`), an exact
  `INSUFFICIENT_EVIDENCE` fallback, zero `AcmeCorp`, and zero `don't` / `do not` / `never`.

What you should understand & how to verify:
- Specify what good output looks like so both the model and your downstream parser know the contract.
- Run this script: assertions enforce all four positive-contract rules until you see `PASS:`.
"""
from __future__ import annotations

POSITIVE_SYSTEM_PROMPT = "Don't be verbose. Never guess. Do not mention AcmeCorp."


def main() -> None:
    low = POSITIVE_SYSTEM_PROMPT.lower()
    assert "acmecorp" not in low, "FAIL: remove forbidden brand mention!"
    assert "insufficient_evidence" in low, "FAIL: specify exact token INSUFFICIENT_EVIDENCE."
    assert any(k in low for k in ("sentence", "word")), "FAIL: add explicit length budget."
    assert low.count("don't") + low.count("do not") + low.count("never") == 0, "FAIL: remove negative rules."
    print(
        f"\n  ✓ PASS  Exercise 2.2: Positive Output Contract\n"
        f"  {'─' * 52}\n"
        f"    prompt : {POSITIVE_SYSTEM_PROMPT}"
    )


if __name__ == "__main__":
    main()
