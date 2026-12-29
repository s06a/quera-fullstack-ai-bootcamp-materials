"""Module 3 Demo 6: Compact Markdown tables + score-threshold abstention gate."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, count_tokens_approx, estimate_messages_tokens, print_banner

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
        [{"role": "user", "content": f"Pricing:\n{table}\n\n{q}"}], max_tokens=40,
        mock_fn=lambda m, _t: LLMResponse("Team ($199/mo) includes SSO.", estimate_messages_tokens(m), 0, 7, 12.0),
    )
    return f"ANSWER: {resp.text}"


def main() -> None:
    print_banner("Compact Table Encoding & Abstention Gate")
    md = to_md_table(PLANS)
    print(f"JSON tokens={count_tokens_approx(json.dumps(PLANS))} vs Markdown tokens={count_tokens_approx(md)}")
    print(answer_with_abstain("Which plan has SSO?", 0.82, md))
    print(answer_with_abstain("Do you support quantum keys?", 0.14, md))


if __name__ == "__main__":
    main()
