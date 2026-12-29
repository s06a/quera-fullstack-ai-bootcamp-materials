"""Exercise 1.5: Apply separate per-1M rates for uncached input, cached input, and output tokens."""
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
    print(f"PASS: exact request cost = ${actual:.6f}")


if __name__ == "__main__":
    main()
