"""Exercise 1.3: Replace Naive Word-Count Budgeting with Token Budgeting.

Why this matters:
- Context windows are enforced in tokens (input + output combined), so word-count checks cause
  sudden production HTTP 400 overflow errors and truncated assistant responses.

The catch:
- Two bugs hide in `len(text.split()) <= window_limit`:
  1. Dense JSON (no spaces!) looks like "1 word" even though it spans hundreds of tokens, and
     Persian text tokenizes far less densely than English prose.
  2. Even if input fits alone, the model needs reserved headroom for `max_output_tokens`.

Wrong (current bug) vs. Right (expected fix):
- Wrong: comparing whitespace word count directly against `window_limit`.
- Right: checking `count_tokens_approx(text) + max_output_tokens <= window_limit`.

What you should understand & how to verify:
- Always budget using a tokenizer (never word counts) and always reserve output headroom.
- Run this script: assertions verify oversized dense JSON and Persian strings return `False`
  while `"short hello world"` still returns `True`.
"""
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
    print(
        f"\n  ✓ PASS  Exercise 1.3: Tokenizer Budget & Headroom\n"
        f"  {'─' * 52}\n"
        f"    dense_json    : ~{count_tokens_approx(dense_json)} tok -> rejected\n"
        f"    persian       : ~{count_tokens_approx(persian)} tok -> rejected\n"
        f"    short_english : ~{count_tokens_approx('short hello world')} tok -> accepted"
    )


if __name__ == "__main__":
    main()
