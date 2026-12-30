"""Module 4 Demo 5: Hysteresis Compaction & Verbatim Pinned Invariants.

Why this matters:
- Two hidden bugs ruin naive compaction: compacting on every turn destroys KV-cache reuse, and
  letting an LLM summarize critical rules silently erodes negations, numbers, and filenames.

The catch:
- Why hysteresis (`trigger=70%`, `target=35%`)? If you compact at 70% down to 68%, the very next
  turn triggers compaction again and constantly invalidates your prefix cache!
- Why pin? Prose summarizers love softening `"Do NOT edit auth.py"` or `"p95 < 150ms"` into vague
  phrases like `"edit carefully and stay fast"`.

Wrong vs. Right:
- Wrong: summarizing everything every turn into free-form prose.
- Right: compacting with a wide trigger/target hysteresis gap, using structured sections
  (`Confirmed Facts`, `Open Issues`), and storing invariants verbatim outside the summary.

What this demo does & what to look for:
- Triggers compaction at `760/1000`, prints the untouched `pinned` list alongside a structured
  live LLM summary so you see both layers working together.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_block, print_section, print_table


def main() -> None:
    print_banner("Hysteresis Compaction & Pinned Invariants")
    limit, used = 1000, 760
    trigger, target = int(limit * 0.70), int(limit * 0.35)
    pinned = ["Do NOT edit auth.py", "Keep p95 < 150ms", "Branch: fix/checkout-pool"]
    print_section("Compaction Trigger")
    print_table(
        ["Used", "Limit", "Trigger (70%)", "Target (35%)", "Compact?"],
        [[used, limit, trigger, target, format_status(used >= trigger, "YES", "NO")]],
        [">", ">", ">", ">", "<"],
    )
    resp = call_llm(
        [{"role": "user", "content": "Summarize in 2 bullets (Confirmed Facts, Open Issues): DB pool exhausted; auth.py untouched; retry pending."}],
        max_tokens=60,
    )
    print_section("Verbatim Pinned Invariants")
    for item in pinned:
        print(f"  • {item}")
    print_section("Structured Summary")
    print_block("LLM Summary", resp.text)


if __name__ == "__main__":
    main()
