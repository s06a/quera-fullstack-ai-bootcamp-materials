"""Exercise 2.4: Fix JSON Schema Field Order & Missing Escape Hatch.

Why this matters:
- Schema design directly impacts semantic accuracy—poorly ordered schemas force premature guesses,
  and closed enums without an escape hatch force ambiguous cases into the wrong bucket.

The catch:
- LLMs emit JSON strictly left-to-right. In Python dicts (3.7+), key insertion order is preserved,
  so putting `decision` first makes the model decide on token #3 before writing `evidence_quote`
  or `reasoning`.

Wrong (current bug) vs. Right (expected fix):
- Wrong: `decision` first, and `enum: ["approve", "deny"]` with no escape hatch.
- Right: `evidence_quote` and `reasoning` placed before `decision`, plus `"unknown"` or `"other"`
  inside `decision["enum"]` for ambiguous cases.

What you should understand & how to verify:
- Always put grounding/reasoning fields before verdict enums and leave room to abstain.
- Run this script: assertions verify both key order and the escape-hatch enum value.
"""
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
    print(
        f"\n  ✓ PASS  Exercise 2.4: Evidence-First Schema\n"
        f"  {'─' * 52}\n"
        f"    field_order : {' -> '.join(keys)}\n"
        f"    enum        : {enums}"
    )


if __name__ == "__main__":
    main()
