"""Exercise 2.4: Put evidence_quote & reasoning BEFORE decision, and add 'unknown' to enum."""
from __future__ import annotations

REFUND_SCHEMA = {
    "properties": {
        "decision": {"type": "string", "enum": ["approve", "deny"]},
        "reasoning": {"type": "string"},
        "evidence_quote": {"type": "string"},
    },
}


def main() -> None:
    keys = list(REFUND_SCHEMA["properties"])
    assert keys.index("evidence_quote") < keys.index("decision") and keys.index("reasoning") < keys.index("decision"), f"FAIL: bad order {keys}"
    enums = REFUND_SCHEMA["properties"]["decision"]["enum"]
    assert "unknown" in enums or "other" in enums, f"FAIL: missing escape hatch in {enums}"
    print(f"PASS: evidence-first schema order={keys}, enum={enums}")


if __name__ == "__main__":
    main()
