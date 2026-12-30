"""Module 1 Demo 5: Tokenization Edge Cases (JSON, UUIDs, URLs, Persian).

Why this matters:
- Models do not see words or characters—they see subword token IDs. Naive budgeting causes sudden
  context-overflow 400 errors and quietly wastes 20-70% of your token budget on formatting junk.

The catch:
- `len(text.split())` and character counts lie badly on non-prose data:
  * Pretty-printed JSON indentation burns tokens on spaces and newlines.
  * Raw UUIDs and signed URL query strings (`?X-Amz-Signature=...`) shatter into dozens of tokens.
  * Non-Latin scripts like Persian often use 2x-4x more tokens than the same meaning in English.
- Note: `count_tokens_approx()` uses `tiktoken` (`cl100k_base`) if installed, or a heuristic
  fallback otherwise—always measure budgets with your target model's actual tokenizer.

Wrong vs. Right:
- Wrong: sending `json.dumps(..., indent=4)`, raw UUIDs, full signed URLs, or budgeting by words.
- Right: using compact JSON or Markdown tables, short aliases (`R1`, `R2`), and stripped URLs.

What this demo does & what to look for:
- Prints `chars`, `words`, and `est_tokens` side by side for the exact same data in different
  encodings—notice how `words` completely fails to predict token cost.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import count_tokens_approx, print_banner, print_section, print_table

RECORDS = [
    {"id": "550e8400-e29b-41d4-a716-446655440000", "plan": "Pro", "usd": 49},
    {"id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8", "plan": "Team", "usd": 199},
]
SIGNED_URL = "https://s3.amazonaws.com/b/inv.pdf?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Signature=9f86d081884c7d659a2feaa0"


def main() -> None:
    print_banner("Tokenization Edge Cases")
    table = "| id | plan | usd |\n|---|---|---|\n" + "\n".join(f"| R{i} | {r['plan']} | {r['usd']} |" for i, r in enumerate(RECORDS, 1))
    samples = [
        ("JSON indent=4 + UUIDs", json.dumps(RECORDS, indent=4)),
        ("Compact JSON + UUIDs", json.dumps(RECORDS, separators=(",", ":"))),
        ("Markdown table + alias", table),
        ("Signed S3 URL", SIGNED_URL),
        ("Stripped URL", SIGNED_URL.split("?")[0]),
        ("English", "The server is down because the DB pool is full."),
        ("Persian", "سرور از دسترس خارج شده است زیرا ظرفیت پایگاه داده پر شده است."),
    ]
    rows = [[name, len(txt), len(txt.split()), count_tokens_approx(txt)] for name, txt in samples]
    print_section("Token Count Comparison")
    print_table(["Format / Sample", "chars", "words", "est_tokens"], rows, ["<", ">", ">", ">"])


if __name__ == "__main__":
    main()
