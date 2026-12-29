"""Exercise 3.5: Return 'ABSTAIN' without calling llm_fn when best_score < min_score."""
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
    print("PASS: abstention gate prevented unnecessary/hallucinated LLM call.")


if __name__ == "__main__":
    main()
