"""Module 4 Demo 5: Hysteresis Compaction & Verbatim Pinned Invariants.

What this demo shows:
When an AI agent's context window fills up, we have to compress old history.
Naive compaction has two bugs:
1. Compacting almost every turn (e.g., 70% -> 68%) constantly changes the prompt
   prefix and breaks KV-cache reuse, making every turn slower and costlier.
2. Asking an LLM to summarize critical rules softens exact details (for example,
   "Do NOT edit auth.py" can turn into "be careful with auth code").

How this demo fixes both bugs:
1. Hysteresis gap (trigger=70%, target=35%):
   Only compact once usage hits 700 tokens, and compact down to 350 tokens.
   The 350-token buffer lets several future turns run without re-compacting.
2. Two-layer memory after compaction:
   - Layer 1 (Verbatim Pinned Invariants): Critical rules NEVER go to the LLM.
     They are copied back word-for-word.
   - Layer 2 (Structured Summary): Only disposable working notes go to the LLM,
     summarized into fixed sections ("Confirmed Facts", "Open Issues").
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import (
    call_llm,
    format_status,
    print_banner,
    print_block,
    print_section,
    print_table,
)


def main() -> None:
    print_banner("Hysteresis Compaction & Pinned Invariants")

    # -------------------------------------------------------------------------
    # Step 1: Configure the context budget and separate critical rules from notes
    # -------------------------------------------------------------------------
    context_limit = 1000
    current_tokens = 760
    trigger_tokens = int(context_limit * 0.70)  # Start compacting at 700 tokens
    target_tokens = int(context_limit * 0.35)   # Compact down to 350 tokens
    buffer_tokens = trigger_tokens - target_tokens

    # Layer 1: Must stay EXACT. We never send this list to the summarizer.
    pinned_rules = [
        "Do NOT edit auth.py",
        "Keep p95 < 150ms",
        "Branch: fix/checkout-pool",
    ]

    # Layer 2 source: Safe to compress because exact phrasing isn't critical.
    working_notes = (
        "DB checkout pool is exhausted; auth.py has not been modified; "
        "retry fix is still pending."
    )

    # -------------------------------------------------------------------------
    # Step 2: Check whether we hit the compaction trigger
    # -------------------------------------------------------------------------
    should_compact = current_tokens >= trigger_tokens

    print_section("Step 1: Check Compaction Trigger")
    print("  Rule: Only compact at >= 70%, and shrink down to 35% to leave headroom.\n")
    print_table(
        ["Used", "Limit", "Trigger (70%)", "Target (35%)", "Gap / Buffer", "Compact?"],
        [[
            current_tokens,
            context_limit,
            trigger_tokens,
            target_tokens,
            buffer_tokens,
            format_status(should_compact, "YES", "NO"),
        ]],
        [">", ">", ">", ">", ">", "<"],
    )

    # Show why the wide gap matters across upcoming turns (no LLM calls needed)
    print_section("Step 2: Why the Gap Matters (Hysteresis Across Turns)")
    print("  Notice how turns between 350 and 699 skip compaction and reuse the KV-cache.\n")
    turn_scenarios = [
        ("Now (over trigger)", current_tokens),
        ("After compacting + 80 tokens", target_tokens + 80),
        ("Next turn + 150 tokens", target_tokens + 230),
        ("Later turn + 140 tokens", target_tokens + 370),
    ]
    rows = []
    for label, tokens in turn_scenarios:
        triggers = tokens >= trigger_tokens
        action = f"Compact to ~{target_tokens}" if triggers else "Skip (reuse KV-cache)"
        rows.append([label, tokens, format_status(triggers, "YES", "NO"), action])
    print_table(
        ["Turn", "Tokens", "Compact?", "What Happens"],
        rows,
        ["<", ">", "<", "<"],
    )

    # -------------------------------------------------------------------------
    # Step 3: Compact ONLY the working notes (never the pinned rules)
    # -------------------------------------------------------------------------
    print_section("Step 3: Summarize Only Working Notes")
    print("  Pinned rules are NOT sent to the LLM below.\n")
    print_block("Input Sent to LLM (Working Notes Only)", working_notes)

    if should_compact:
        prompt = (
            "Summarize these notes into exactly 2 bullets labeled "
            "'Confirmed Facts' and 'Open Issues'.\n"
            f"Notes: {working_notes}"
        )
        resp = call_llm([{"role": "user", "content": prompt}], max_tokens=80)
        summary_text = resp.text
    else:
        summary_text = "(Skipped — usage is below the 70% trigger.)"

    # -------------------------------------------------------------------------
    # Step 4: Display the final two-layer context handed to the next LLM turn
    # -------------------------------------------------------------------------
    print_section("Step 4: Final Context After Compaction")
    print("  Layer 1 — Verbatim Pinned Invariants (untouched, NOT summarized):")
    for rule in pinned_rules:
        print(f"    • {rule}")
    print()
    print_block("Layer 2 — Structured LLM Summary (from working notes only)", summary_text)

    print_section("Key Takeaway")
    print("  • Hysteresis (70% -> 35%) stops compaction from thrashing every turn.")
    print("  • Pinning keeps exact negations, thresholds, and filenames safe from drift.")
    print("  • Structured bullets keep facts and open issues easy for the model to read.")


if __name__ == "__main__":
    main()