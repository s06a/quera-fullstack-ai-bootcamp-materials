"""Exercise 1.2: Eliminate JSON Whitespace, UUID & Signed-URL Token Bloat.

Why this matters:
- Raw API responses passed straight into context routinely waste 40-70% of input tokens on
  indentation, random UUIDs, and cryptographic URL signatures the model cannot use.

The catch:
- Compacting JSON alone (`separators=(",", ":")`) is NOT enough here—you also have to strip
  useless high-token noise (signed query strings) and alias long UUIDs (`O1`, `O2`, ...) without
  dropping the meaningful fields the model actually needs (`inv_0.pdf`, `Pro`, `paid`).

Wrong (current bug) vs. Right (expected fix):
- Wrong: returning `json.dumps(orders, indent=4)` with full UUIDs and `?X-Amz-Signature=...`.
- Right: replacing UUIDs with short local aliases, stripping `?query` parameters from URLs, and
  encoding compactly (compact JSON or a Markdown table) under 180 estimated tokens.

What you should understand & how to verify:
- Preprocess and project tool/DB payloads before injecting them into the window.
- Run this script: assertions verify signatures and UUID prefixes are removed, key order facts
  remain, and `count_tokens_approx(packed) < 180`.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from llm_client import count_tokens_approx

ORDERS = [
    {
        "order_uuid": f"550e8400-e29b-41d4-a716-44665544000{i}",
        "plan": "Pro", "status": "paid",
        "invoice_url": f"https://files.example.com/inv_{i}.pdf?X-Amz-Signature=abcdef0123456789abcdef0123456789",
    }
    for i in range(4)
]


def pack_orders(orders: list[dict]) -> str:
    # BUG: indent=4, raw UUIDs, and signed URL query params blow up tokens!
    return json.dumps(orders, indent=4)


def main() -> None:
    packed = pack_orders(ORDERS)
    tokens = count_tokens_approx(packed)
    assert "X-Amz-Signature" not in packed, "FAIL: strip URL query params!"
    assert "550e8400-e29b-41d4" not in packed, "FAIL: replace raw UUIDs with short aliases!"
    assert tokens < 180, f"FAIL: {tokens} est tokens (target < 180)."
    assert "inv_0.pdf" in packed and "Pro" in packed and "paid" in packed
    print(
        f"\n  ✓ PASS  Exercise 1.2: Compact Order Packing\n"
        f"  {'─' * 52}\n"
        f"    est_tokens    : {tokens} (target < 180)\n"
        f"    packed_chars  : {len(packed)}"
    )


if __name__ == "__main__":
    main()
