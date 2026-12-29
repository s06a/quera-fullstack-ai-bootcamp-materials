"""Exercise 3.4: Reject unknown citation IDs and non-verbatim quotes."""
from __future__ import annotations


def verify_citations(citations: list[dict], source_map: dict[str, str]) -> bool:
    # BUG: accepts any non-empty citation list without checking IDs or quotes!
    return len(citations) > 0


def main() -> None:
    src = {"C1": "Annual plans are refundable within 14 days of purchase."}
    assert verify_citations([{"id": "C1", "quote": "refundable within 14 days"}], src) is True
    assert verify_citations([{"id": "C99", "quote": "refundable within 14 days"}], src) is False, "FAIL: unknown ID!"
    assert verify_citations([{"id": "C1", "quote": "refund for 30 days"}], src) is False, "FAIL: non-verbatim quote!"
    print("PASS: citation verifier validated IDs and verbatim quotes.")


if __name__ == "__main__":
    main()
