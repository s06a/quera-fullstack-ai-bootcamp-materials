"""Module 2 Demo 6: Evidence-first structured JSON + closed enum + 1-retry repair."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner, strip_json_fences

CATS, SEVS, FENCE = {"billing_error", "bug", "feature_request", "other"}, {"low", "medium", "high"}, "`" * 3


def validate(obj: dict) -> dict:
    for k in ("evidence_quote", "reasoning", "category", "severity"):
        if not isinstance(obj.get(k), str):
            raise ValueError(f"Bad field: {k}")
    if obj["category"] not in CATS or obj["severity"] not in SEVS:
        raise ValueError("Invalid enum value")
    return obj


def main() -> None:
    print_banner("Evidence-First Schema & Bounded Repair")
    bad_raw = f'{FENCE}json\n{{"evidence_quote":"charged twice","reasoning":"dup","category":"urgent_refund","severity":"high"}}\n{FENCE}'
    resp = call_llm(
        [{"role": "user", "content": "Triage JSON (evidence_quote, reasoning, category, severity): charged twice on INV-402"}],
        max_tokens=100, mock_fn=lambda m, _t: LLMResponse(bad_raw, estimate_messages_tokens(m), 0, 22, 14.0),
    )
    try:
        parsed, retries = validate(json.loads(strip_json_fences(resp.text))), 0
    except (json.JSONDecodeError, ValueError):
        fixed = call_llm(
            [{"role": "user", "content": f"Fix enum in: {resp.text}"}], max_tokens=100,
            mock_fn=lambda m, _t: LLMResponse(json.dumps({"evidence_quote": "charged twice", "reasoning": "dup", "category": "billing_error", "severity": "high"}), estimate_messages_tokens(m), 0, 22, 12.0),
        )
        parsed, retries = validate(json.loads(strip_json_fences(fixed.text))), 1
    print(f"Retries={retries} | Valid JSON={json.dumps(parsed)}")


if __name__ == "__main__":
    main()
