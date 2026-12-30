"""Module 2 Demo 5: Decomposed Pipeline vs. One Mega-Prompt.

Why this matters:
- Cramming extraction, policy verification, and executive summarization into one prompt creates
  hard-to-debug failures where fixing one step breaks the others.

The catch:
- Splitting into 3 sequential calls adds round-trip latency compared to a single call. The payoff
  is cleaner per-stage context, independent unit testing/caching, and model routing (e.g., cheap
  fast model for extraction, stronger model for risk judgment)—never decompose purely for style.

Wrong vs. Right:
- Wrong: one mega-prompt carrying raw contract text, all policy rules, and output formatting at once.
- Right: 3 focused stages passing only compact distilled output forward (`clauses -> risks -> summary`).

What this demo does & what to look for:
- Inspect each printed stage output (`Stage 1`, `Stage 2`, `Stage 3`) and notice how easy it is
  to pinpoint which exact stage erred if the final summary looks wrong.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_section

CONTRACT = "Sec 4: Vendor may raise renewal fees 25% with 15d notice. Sec 7: Liability cap 12m fees. Sec 9: Terminate 60d notice."


def main() -> None:
    print_banner("Decomposed 3-Stage Contract Review Pipeline")
    s1 = call_llm(
        [{"role": "system", "content": "Extract pricing, liability, termination clauses concisely."}, {"role": "user", "content": CONTRACT}],
        max_tokens=80,
    )
    s2 = call_llm(
        [{"role": "system", "content": "Flag risks vs policy (max 10% raise, >=30d notice)."}, {"role": "user", "content": s1.text}],
        max_tokens=60,
    )
    s3 = call_llm(
        [{"role": "system", "content": "Write 1-sentence exec summary."}, {"role": "user", "content": s2.text}],
        max_tokens=50,
    )
    print_section("Input Contract")
    print_block("Contract", CONTRACT)
    print_section("Pipeline Stages")
    print_block("Stage 1 — Extract Clauses", s1.text)
    print_block("Stage 2 — Policy Risk Check", s2.text)
    print_block("Stage 3 — Executive Summary", s3.text)


if __name__ == "__main__":
    main()
