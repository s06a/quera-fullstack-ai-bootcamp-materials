"""Exercise 2.2: Rewrite POSITIVE_SYSTEM_PROMPT with positive contracts, length budget, and INSUFFICIENT_EVIDENCE."""
from __future__ import annotations

POSITIVE_SYSTEM_PROMPT = "Don't be verbose. Never guess. Do not mention AcmeCorp."


def main() -> None:
    low = POSITIVE_SYSTEM_PROMPT.lower()
    assert "acmecorp" not in low, "FAIL: remove forbidden brand mention!"
    assert "insufficient_evidence" in low, "FAIL: specify exact token INSUFFICIENT_EVIDENCE."
    assert any(k in low for k in ("sentence", "word")), "FAIL: add explicit length budget."
    assert low.count("don't") + low.count("do not") + low.count("never") == 0, "FAIL: remove negative rules."
    print("PASS: positive output contract verified.")


if __name__ == "__main__":
    main()
