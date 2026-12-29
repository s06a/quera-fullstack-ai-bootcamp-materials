"""Module 1 Demo 5: Tokenization edge cases across JSON, UUIDs, URLs, and Persian."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import count_tokens_approx, print_banner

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
    for name, txt in samples:
        print(f"{name:<24} | chars={len(txt):<4} | words={len(txt.split()):<2} | est_tokens={count_tokens_approx(txt)}")


if __name__ == "__main__":
    main()
