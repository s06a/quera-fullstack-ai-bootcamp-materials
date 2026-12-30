"""Module 1 Demo 5: Tokenization Edge Cases (JSON, UUIDs, URLs, Persian).

Why this matters:
- LLMs do NOT read words or characters—they read subword token IDs.
- Every token eats both your **context window** and your **API bill**.
- Naive budgeting (`len(text.split())` or "~4 chars per token") breaks badly on non-prose data and
  non-Latin scripts, causing surprise 400 context-overflow errors and 20-80% wasted budget.

What students should catch (3 core traps):
1. **Formatting & random IDs are silent token taxes:**
   Pretty-printed JSON (`indent=4`), repeated keys, and raw UUIDs contain zero extra meaning for
   the model, yet inflate token cost dramatically. Map UUIDs to short aliases (`R1`, `R2`) for
   the prompt and map them back in code afterward.
2. **Word count (`len(text.split())`) lies badly on structured/opaque strings:**
   A single signed S3 URL has `words = 1` in Python, yet shatters into dozens of subword tokens.
3. **"~4 chars per token" is an English-prose rule of thumb, not a law:**
   Non-Latin scripts like Persian (and hex/random strings) typically burn ~2x-4x more tokens for
   the exact same meaning as English.

Note:
- `count_tokens_approx()` uses `tiktoken` (`cl100k_base`) if installed, or a heuristic fallback.
  In production, always measure budgets with your target model's actual tokenizer.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import count_tokens_approx, print_banner, print_block, print_section, print_table

RECORDS = [
    {"id": "550e8400-e29b-41d4-a716-446655440000", "plan": "Pro", "usd": 49},
    {"id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8", "plan": "Team", "usd": 199},
]
SIGNED_URL = (
    "https://s3.amazonaws.com/b/inv.pdf"
    "?X-Amz-Algorithm=AWS4-HMAC-SHA256"
    "&X-Amz-Signature=9f86d081884c7d659a2feaa0"
)
ENGLISH_TEXT = "The server is down because the DB pool is full."
PERSIAN_TEXT = "سرور از دسترس خارج شده است زیرا ظرفیت پایگاه داده پر شده است."


def fmt_vs_baseline(tok: int, base: int) -> str:
    if base <= 0:
        return "—"
    if tok == base:
        return "baseline"
    if tok < base:
        return f"-{(base - tok) / base * 100:.0f}%"
    return f"{tok / base:.1f}x"


def build_rows(
    samples: list[tuple[str, str]], *, metric: str = "tok/word"
) -> tuple[list[list[object]], list[int]]:
    toks = [count_tokens_approx(txt) for _, txt in samples]
    base = toks[0]
    rows: list[list[object]] = []
    for (label, txt), tok in zip(samples, toks):
        chars = len(txt)
        words = len(txt.split())
        if metric == "tok/word":
            ratio = f"{tok / words:.1f}" if words else "—"
        else:
            ratio = f"{chars / tok:.1f}" if tok else "—"
        rows.append([label, chars, words, tok, ratio, fmt_vs_baseline(tok, base)])
    return rows, toks


def preview_token_splits() -> str | None:
    try:
        import tiktoken  # type: ignore[import-not-found]
    except ImportError:
        return None

    enc = tiktoken.get_encoding("cl100k_base")
    items = [
        ("English", ENGLISH_TEXT),
        ("UUID only", RECORDS[0]["id"]),
        ("URL signature", "X-Amz-Signature=9f86d081884c7d659a2feaa0"),
    ]
    lines = []
    for label, text in items:
        pieces = [enc.decode([tid]) for tid in enc.encode(text)]
        lines.append(f"{label:<14} ({len(pieces):>2} tok): {pieces}")

    # Show Persian count separately to avoid RTL bidi reordering inside Python list brackets.
    fa_count = len(enc.encode(PERSIAN_TEXT))
    en_count = len(enc.encode(ENGLISH_TEXT))
    ratio = f"{fa_count / en_count:.1f}x" if en_count else "—"
    lines.append(
        f"{'Persian':<14} ({fa_count:>2} tok): {ratio} more tokens than the same English sentence"
    )
    return "\n".join(lines)


def main() -> None:
    print_banner("Tokenization Edge Cases: Why Words & Chars Lie")

    # 1. Structured data: isolate whitespace waste, UUID waste, and JSON punctuation waste.
    aliased_records = [
        {"id": f"R{i}", "plan": r["plan"], "usd": r["usd"]}
        for i, r in enumerate(RECORDS, 1)
    ]
    md_table = "| id | plan | usd |\n|---|---|---|\n" + "\n".join(
        f"| R{i} | {r['plan']} | {r['usd']} |" for i, r in enumerate(RECORDS, 1)
    )
    data_samples = [
        ("1. JSON indent=4 + UUIDs", json.dumps(RECORDS, indent=4)),
        ("2. Compact JSON + UUIDs", json.dumps(RECORDS, separators=(",", ":"))),
        ("3. Compact JSON + aliases", json.dumps(aliased_records, separators=(",", ":"))),
        ("4. Markdown table + aliases", md_table),
    ]
    data_rows, data_toks = build_rows(data_samples, metric="tok/word")
    print_section("1) Same Data, Different Encoding (isolate each waste source)")
    print_table(
        ["Encoding", "chars", "words", "est_tok", "tok/word", "vs #1"],
        data_rows,
        ["<", ">", ">", ">", ">", ">"],
    )

    # 2. Opaque URLs: word count fails catastrophically.
    stripped_url = SIGNED_URL.split("?")[0]
    url_samples = [
        ("Signed S3 URL", SIGNED_URL),
        ("Stripped URL", stripped_url),
    ]
    url_rows, url_toks = build_rows(url_samples, metric="tok/word")
    print_section("2) URLs: Why len(text.split()) Fails")
    print_table(
        ["Sample", "chars", "words", "est_tok", "tok/word", "vs Signed"],
        url_rows,
        ["<", ">", ">", ">", ">", ">"],
    )

    # 3. Multilingual: same meaning, very different token cost & chars/token.
    lang_samples = [
        ("English", ENGLISH_TEXT),
        ("Persian", PERSIAN_TEXT),
    ]
    lang_rows, lang_toks = build_rows(lang_samples, metric="chars/tok")
    print_section("3) Same Meaning, Different Language (~4 chars/tok breaks)")
    print_table(
        ["Language", "chars", "words", "est_tok", "chars/tok", "vs English"],
        lang_rows,
        ["<", ">", ">", ">", ">", ">"],
    )

    # 4. Optional live split view (shows *why* UUIDs/URLs explode into tiny subwords).
    print_section("4) What the Tokenizer Actually Sees (cl100k_base)")
    split_view = preview_token_splits()
    if split_view:
        print_block("Subword Splits", split_view)
    else:
        print_block(
            "Note",
            "Install tiktoken (`pip install tiktoken`) to print exact token-by-token splits.\n"
            "Right now counts are using the fallback heuristic in count_tokens_approx().",
        )

    # 5. Summary of exact takeaways tied to the numbers printed above.
    data_saved_pct = ((data_toks[0] - data_toks[-1]) / data_toks[0] * 100) if data_toks[0] else 0.0
    uuid_saved = data_toks[1] - data_toks[2]
    url_saved_pct = ((url_toks[0] - url_toks[1]) / url_toks[0] * 100) if url_toks[0] else 0.0
    fa_mult = (lang_toks[1] / lang_toks[0]) if lang_toks[0] else 0.0
    print_section("What Students Should Catch")
    print_block(
        "Key Takeaways",
        f"• Encoding matters: identical records drop {data_toks[0]} → {data_toks[-1]} tokens "
        f"(-{data_saved_pct:.0f}%) just by stripping whitespace, UUIDs, and repeated JSON keys.\n"
        f"• Alias IDs before prompting: replacing just those 2 UUIDs with R1/R2 saved "
        f"{uuid_saved} tokens while keeping exact meaning (map back in Python after the call).\n"
        f"• Never budget by words: the signed URL is 1 word but {url_toks[0]} tokens; stripping "
        f"the query string cuts it by {url_saved_pct:.0f}%.\n"
        f"• Non-Latin cost multiplier: the same sentence in Persian cost {fa_mult:.1f}x more "
        f"tokens than English—budget with the target model's real tokenizer.",
    )


if __name__ == "__main__":
    main()