"""Module 2 Demo 5: Decomposed Pipeline vs. One Mega-Prompt.

Why this matters:
- Cramming extraction, policy verification, and executive summarization into one prompt creates
  hard-to-debug failures where fixing one step breaks the others.

The catch:
- Splitting into 3 sequential calls adds round-trip latency and extra system-prompt overhead
  compared to a single call.
- The payoff is cleaner per-stage context, independent unit testing/caching, easier debugging,
  and **model routing** (cheap fast model for extraction/summary, stronger model for risk
  judgment)—never decompose purely for style.

Wrong vs. Right:
- Wrong: one mega-prompt carrying raw contract text, all policy rules, and output formatting
  at once (black box: hard to tell *which* step failed).
- Right: 3 focused stages passing only compact distilled output forward:
  `contract -> clauses -> risks -> exec summary`.

What this demo does & what to look for:
1. Runs the exact same contract & policy through **Approach A (1 mega-prompt)** and
   **Approach B (3-stage decomposed pipeline)**.
2. Prints every intermediate artifact in Approach B alongside `in_tok`, `out_tok`, and `latency`.
3. Compares total calls, tokens, wall-clock latency, violation recall (`25%` & `15d`), and
   debuggability in one side-by-side table.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import (
    call_llm,
    count_tokens_approx,
    format_status,
    print_banner,
    print_block,
    print_section,
    print_table,
)

CONTRACT = (
    "Sec 4: Vendor may raise renewal fees 25% with 15d notice. "
    "Sec 7: Liability cap 12m fees. "
    "Sec 9: Terminate 60d notice."
)
POLICY = "Policy: max 10% renewal fee raise; >=30d notice for renewal increases and termination."
MAX_TOKENS = 512


def get_out_tokens(resp: object) -> int:
    val = getattr(resp, "completion_tokens", None) or getattr(resp, "output_tokens", None)
    if val is not None:
        return int(val)
    return count_tokens_approx(getattr(resp, "text", ""))


def display_text(resp: object) -> str:
    text = getattr(resp, "text", "").strip()
    return text if text else f"(empty — resp={resp!r})"


def check_violations(text: str) -> str:
    """Both violations in CONTRACT are the 25% renewal raise and 15d notice."""
    found = []
    if re.search(r"\b25\s*%", text):
        found.append("25%")
    if re.search(r"\b15\s*(?:-?\s*days?|d)\b", text, flags=re.IGNORECASE):
        found.append("15d")
    label = f"{len(found)}/2 ({', '.join(found) or 'none'})"
    return format_status(len(found) == 2, label, label)


def main() -> None:
    print_banner("Decomposed 3-Stage Pipeline vs. One Mega-Prompt")

    print_section("1) Input Contract & Policy")
    print_block("Contract", CONTRACT)
    print_block("Policy (expected violations: 25% fee raise, 15d notice)", POLICY)

    # ── Approach A: Single Mega-Prompt ──────────────────────────────────────
    print_section("2) Approach A: One Mega-Prompt (1 call, black box)")
    mega = call_llm(
        [
            {
                "role": "system",
                "content": (
                    "Read the contract, extract pricing/liability/termination clauses, "
                    f"check them against {POLICY} "
                    "and return ONLY a 1-sentence executive summary naming any violations."
                ),
            },
            {"role": "user", "content": CONTRACT},
        ],
        max_tokens=MAX_TOKENS,
    )
    mega_out_tok = get_out_tokens(mega)
    print_block(
        f"Mega-Prompt output  (in={mega.prompt_tokens}, out={mega_out_tok}, "
        f"{mega.latency_ms:.0f}ms)",
        display_text(mega),
    )

    # ── Approach B: Decomposed 3-Stage Pipeline ─────────────────────────────
    print_section("3) Approach B: Decomposed 3-Stage Pipeline (3 focused calls)")
    s1 = call_llm(
        [
            {
                "role": "system",
                "content": "Extract pricing, liability, and termination clauses concisely.",
            },
            {"role": "user", "content": CONTRACT},
        ],
        max_tokens=MAX_TOKENS,
    )
    s2 = call_llm(
        [
            {
                "role": "system",
                "content": f"Flag policy violations concisely. {POLICY}",
            },
            {"role": "user", "content": s1.text.strip()},
        ],
        max_tokens=MAX_TOKENS,
    )
    s3 = call_llm(
        [
            {
                "role": "system",
                "content": "Write a 1-sentence executive summary naming all violations.",
            },
            {"role": "user", "content": s2.text.strip()},
        ],
        max_tokens=MAX_TOKENS,
    )

    stages = [
        ("Stage 1: Extract clauses", "raw contract", "cheap/fast model", s1),
        ("Stage 2: Policy risk check", "Stage 1 output", "strong reasoning model", s2),
        ("Stage 3: Exec summary", "Stage 2 output", "cheap/fast model", s3),
    ]
    for title, inp_src, route_hint, resp in stages:
        out_tok = get_out_tokens(resp)
        print_block(
            f"{title}  [input: {inp_src} | prod route: {route_hint} | "
            f"in={resp.prompt_tokens}, out={out_tok}, {resp.latency_ms:.0f}ms]",
            display_text(resp),
        )

    # ── Side-by-Side Comparison ─────────────────────────────────────────────
    pipe_in = sum(r.prompt_tokens for _, _, _, r in stages)
    pipe_out = sum(get_out_tokens(r) for _, _, _, r in stages)
    pipe_ms = sum(r.latency_ms for _, _, _, r in stages)

    rows = [
        [
            "A: Mega-Prompt",
            1,
            mega.prompt_tokens,
            mega_out_tok,
            f"{mega.latency_ms:.0f}ms",
            check_violations(mega.text),
            "✗ black box",
        ],
        [
            "  B1: Extract",
            1,
            s1.prompt_tokens,
            get_out_tokens(s1),
            f"{s1.latency_ms:.0f}ms",
            check_violations(s1.text),
            "✓ clauses",
        ],
        [
            "  B2: Risk check",
            1,
            s2.prompt_tokens,
            get_out_tokens(s2),
            f"{s2.latency_ms:.0f}ms",
            check_violations(s2.text),
            "✓ risks",
        ],
        [
            "  B3: Exec summary",
            1,
            s3.prompt_tokens,
            get_out_tokens(s3),
            f"{s3.latency_ms:.0f}ms",
            check_violations(s3.text),
            "✓ summary",
        ],
        [
            "B: Pipeline TOTAL",
            3,
            pipe_in,
            pipe_out,
            f"{pipe_ms:.0f}ms",
            check_violations(s3.text),
            "✓ per-stage",
        ],
    ]

    print_section("4) Side-by-Side Comparison")
    print_table(
        ["Approach / Stage", "Calls", "in_tok", "out_tok", "Latency", "Violations", "Debuggable?"],
        rows,
        ["<", ">", ">", ">", ">", "<", "<"],
    )

    lat_diff_ms = pipe_ms - mega.latency_ms
    lat_note = f"+{lat_diff_ms:.0f}ms slower" if lat_diff_ms >= 0 else f"{lat_diff_ms:.0f}ms faster"
    tok_diff = (pipe_in + pipe_out) - (mega.prompt_tokens + mega_out_tok)
    tok_sign = "+" if tok_diff >= 0 else ""

    print_section("What Students Should Catch")
    print_block(
        "Key Takeaways",
        f"• Trade-off (live): Pipeline used 3 calls vs 1 ({lat_note}, {tok_sign}{tok_diff} total tokens).\n"
        "• Debuggability: if a violation disappears in the final summary, check the Violations\n"
        "  column row by row (B1 → B2 → B3) to pinpoint *which* stage dropped it—impossible in A.\n"
        "• Production wins of decomposition:\n"
        "  1. Unit test each stage separately  2. Cache Stage 1 clauses across policy changes\n"
        "  3. Route Stage 1 & 3 to a cheap/fast model and keep the strong model for Stage 2.",
    )


if __name__ == "__main__":
    main()