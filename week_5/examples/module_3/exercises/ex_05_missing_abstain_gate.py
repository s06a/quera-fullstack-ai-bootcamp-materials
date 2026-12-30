"""Exercise 3.5: Add a Retrieval-Score Abstention Gate.

Why this matters:
- When retrieval finds zero relevant evidence, calling the LLM anyway burns tokens and pressures
  the model to hallucinate a plausible-sounding answer.

The catch:
- Abstention should happen *before* the LLM call whenever `best_score < min_score`—do not call
  `llm_fn()` and discard its output afterward (that still wastes latency and cost). Remember in
  production to calibrate `min_score` against your actual retriever/reranker eval scores.

Wrong (current bug) vs. Right (expected fix):
- Wrong: calling `llm_fn()` unconditionally even when `best_score == 0.18`.
- Right: checking `if best_score < min_score: return "ABSTAIN"` before calling `llm_fn()`.

What you should understand & how to verify:
- "I don't know / ABSTAIN" is a first-class production feature that protects faithfulness and cost.
- Run this script: assertions confirm `fake_llm` runs 0 times at `0.18` and 1 time at `0.84`.
"""
from __future__ import annotations

from typing import Callable


def answer_query(best_score: float, llm_fn: Callable[[], str], min_score: float = 0.5) -> str:
    # BUG: calls LLM even when retrieval found no relevant evidence!
    return llm_fn()


def main() -> None:
    calls = 0
    def fake_llm() -> str:
        nonlocal calls; calls += 1; return "Guess!"
    assert answer_query(0.18, fake_llm, 0.5) == "ABSTAIN" and calls == 0, "FAIL: should abstain below threshold!"
    assert answer_query(0.84, fake_llm, 0.5) != "ABSTAIN" and calls == 1, "FAIL: should answer above threshold!"
    print(
        f"\n  ✓ PASS  Exercise 3.5: Score-Threshold Abstention Gate\n"
        f"  {'─' * 52}\n"
        f"    score=0.18 : ABSTAIN (0 LLM calls)\n"
        f"    score=0.84 : answered (1 LLM call)"
    )


if __name__ == "__main__":
    main()
