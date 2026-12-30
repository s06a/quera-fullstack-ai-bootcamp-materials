"""Module 3 Demo 6: Compact Markdown Tables & Abstention Gates.

Why this matters:
- Uniform records waste tokens repeating JSON keys on every row, and calling the LLM when
  retrieval found nothing relevant wastes money while inviting confident hallucinations.

The catch:
- Production assistants have three valid states, not two: *grounded answer*, *abstain (missing
  evidence)*, and *refuse (policy)*. Also note that `threshold=0.45` is purely illustrative—real
  embedding or reranker score distributions vary by model, so calibrate thresholds on your own
  eval set (never assume `0.7` means relevant).

Wrong vs. Right:
- Wrong: sending repetitive JSON arrays and calling the LLM on every query regardless of retrieval
  relevance.
- Right: compacting uniform rows into Markdown tables and gating generation behind a calibrated
  minimum relevance threshold.

What this demo does & what to look for:
- Prints the token savings of Markdown vs. JSON, calls the LLM live for `0.82`, and skips the LLM
  entirely to return `ABSTAIN` for `0.14` ("quantum keys").
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, count_tokens_approx, print_banner, print_block, print_section, print_table

PLANS = [
    {"plan": "Starter", "monthly_usd": 19, "seats": 2, "sso": False},
    {"plan": "Pro", "monthly_usd": 49, "seats": 5, "sso": False},
    {"plan": "Team", "monthly_usd": 199, "seats": 25, "sso": True},
]


def to_md_table(rows: list[dict]) -> str:
    cols = list(rows[0])
    return "\n".join([
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join("---" for _ in cols) + " |",
        *("| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows),
    ])


def answer_with_abstain(q: str, score: float, table: str, threshold: float = 0.45) -> str:
    if score < threshold:
        return "ABSTAIN: No relevant evidence found."
    resp = call_llm(
        [{"role": "user", "content": f"Pricing:\n{table}\n\n{q}"}],
        max_tokens=40,
    )
    return f"ANSWER: {resp.text}"


def main() -> None:
    print_banner("Compact Table Encoding & Abstention Gate")
    md = to_md_table(PLANS)
    print_section("Encoding Cost")
    print_table(
        ["Format", "est_tokens"],
        [
            ["Compact JSON", count_tokens_approx(json.dumps(PLANS))],
            ["Markdown Table", count_tokens_approx(md)],
        ],
        ["<", ">"],
    )
    print_section("Encoded Pricing Table")
    print_block("Markdown", md)
    print_section("Abstention Gate (threshold=0.45)")
    print_block("score=0.82 — Which plan has SSO?", answer_with_abstain("Which plan has SSO?", 0.82, md))
    print_block("score=0.14 — Do you support quantum keys?", answer_with_abstain("Do you support quantum keys?", 0.14, md))


if __name__ == "__main__":
    main()
