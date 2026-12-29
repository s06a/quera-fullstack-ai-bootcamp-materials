"""Exercise 1.3: Use count_tokens_approx() + reserve max_output_tokens instead of len(text.split())."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from llm_client import count_tokens_approx


def fits_context_window(text: str, window_limit: int, max_output_tokens: int) -> bool:
    # BUG: counts whitespace words and ignores reserved output headroom!
    return len(text.split()) <= window_limit


def main() -> None:
    dense_json = '{"items":[' + ",".join(f'{{"id":"{i}","v":"x{i}"}}' for i in range(60)) + "]}"
    persian = "این یک پیام تستی برای بررسی شمارش توکن است. " * 20
    assert not fits_context_window(dense_json, 250, 50), f"FAIL: dense JSON (~{count_tokens_approx(dense_json)} tok) overflows!"
    assert not fits_context_window(persian, 260, 100), f"FAIL: Persian (~{count_tokens_approx(persian)} tok) overflows!"
    assert fits_context_window("short hello world", 100, 20)
    print("PASS: tokenizer budget + output headroom verified.")


if __name__ == "__main__":
    main()
