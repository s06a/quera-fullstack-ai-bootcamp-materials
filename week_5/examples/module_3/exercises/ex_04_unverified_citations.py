"""Exercise 3.4: Verify Citation IDs & Verbatim Quotes Deterministically.

Why this matters:
- Checking `len(citations) > 0` creates false confidence—models happily invent fake IDs (`C99`)
  or misquote numbers (`30 days` instead of `14 days`) inside valid JSON.

The catch:
- Both checks are required together: a real quote attached to an unknown ID (`C99`) is invalid,
  and a real ID (`C1`) paired with an altered quote (`refund for 30 days`) is equally invalid. Also
  note: even a passing check only guarantees quote fidelity, not that the surrounding prose
  interprets the quote faithfully.

Wrong (current bug) vs. Right (expected fix):
- Wrong: `return len(citations) > 0` blindly trusts every citation entry.
- Right: return `False` on empty lists, missing/unknown `id`, or non-empty/missing `quote` not
  found verbatim inside `source_map[id]`; return `True` only when all citations pass.

What you should understand & how to verify:
- Never trust LLM citations without deterministic post-generation verification.
- Run this script: assertions verify valid `C1` passes while `C99` and the altered quote fail.
"""
from __future__ import annotations


def verify_citations(citations: list[dict], source_map: dict[str, str]) -> bool:
    # BUG: accepts any non-empty citation list without checking IDs or quotes!
    return len(citations) > 0


def main() -> None:
    src = {"C1": "Annual plans are refundable within 14 days of purchase."}
    assert verify_citations([{"id": "C1", "quote": "refundable within 14 days"}], src) is True
    assert verify_citations([{"id": "C99", "quote": "refundable within 14 days"}], src) is False, "FAIL: unknown ID!"
    assert verify_citations([{"id": "C1", "quote": "refund for 30 days"}], src) is False, "FAIL: non-verbatim quote!"
    print(
        f"\n  ✓ PASS  Exercise 3.4: Deterministic Citation Verifier\n"
        f"  {'─' * 52}\n"
        f"    valid_C1        : accepted\n"
        f"    unknown_C99     : rejected\n"
        f"    altered_quote   : rejected"
    )


if __name__ == "__main__":
    main()
