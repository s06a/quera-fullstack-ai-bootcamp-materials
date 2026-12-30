"""Exercise 1.5: Fix Token-Cost Accounting Across Input, Cached & Output Rates.

Why this matters:
- Back-of-the-envelope estimates that treat all tokens equally wildly mispredict real monthly
  bills—making teams ignore their two biggest levers: prompt caching and output length control.

The catch:
- Token pricing is strongly asymmetric: cached input is commonly 50-90% cheaper than uncached
  input, while output tokens are commonly 3x-10x more expensive. Here, 1,000 output tokens cost
  5x more than 10,000 cached input tokens!

Wrong (current bug) vs. Right (expected fix):
- Wrong: summing all tokens and multiplying by `price_in_per_m`.
- Right: billing `uncached_input`, `cached_input`, and `output_tokens` separately per 1,000,000
  tokens using their respective rates.

What you should understand & how to verify:
- Unit economics must track uncached input, cached input, and output tokens separately.
- Run this script: the assertion verifies the exact cost for 2k uncached, 10k cached, and 1k
  output tokens (`$0.024000`).
"""
from __future__ import annotations


def compute_cost(
    uncached_input: int, cached_input: int, output_tokens: int,
    price_in_per_m: float = 3.00, price_cached_per_m: float = 0.30, price_out_per_m: float = 15.00,
) -> float:
    # BUG: bills every token at the flat uncached input rate!
    return ((uncached_input + cached_input + output_tokens) / 1_000_000) * price_in_per_m


def main() -> None:
    actual = compute_cost(2_000, 10_000, 1_000)
    expected = (2_000 * 3.00 + 10_000 * 0.30 + 1_000 * 15.00) / 1_000_000
    assert abs(actual - expected) < 1e-9, f"FAIL: got ${actual:.6f}, expected ${expected:.6f}"
    print(
        f"\n  ✓ PASS  Exercise 1.5: Token Cost Accounting\n"
        f"  {'─' * 52}\n"
        f"    request_cost  : ${actual:.6f}\n"
        f"    monthly_100k  : ${actual * 100_000:,.2f}"
    )


if __name__ == "__main__":
    main()
