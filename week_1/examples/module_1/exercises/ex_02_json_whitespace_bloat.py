"""Exercise 1.2: Compact JSON, alias UUIDs, and strip signed URL query strings (<180 est tokens)."""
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
    print(f"PASS: packed orders in {tokens} approx tokens.")


if __name__ == "__main__":
    main()
