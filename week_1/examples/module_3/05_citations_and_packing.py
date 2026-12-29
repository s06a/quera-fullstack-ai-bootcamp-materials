"""Module 3 Demo 5: Edge-biased evidence packing + verbatim citation verification."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner, strip_json_fences

RANKED = [
    ("C1", "Annual plans may be refunded within 14 days of purchase."),
    ("C2", "Monthly plans may be refunded within 7 days of initial billing."),
    ("C3", "Enterprise contracts follow custom MSA refund clauses."),
    ("C4", "Support hours are 09:00-18:00 UTC Monday to Friday."),
]


def verify_citations(output: dict, source_map: dict[str, str]) -> list[str]:
    errs = []
    for c in output.get("citations", []):
        cid, quote = c.get("id", ""), c.get("quote", "")
        if cid not in source_map:
            errs.append(f"Unknown ID: {cid}")
        elif quote not in source_map[cid]:
            errs.append(f"Non-verbatim quote for {cid}: {quote!r}")
    return errs


def main() -> None:
    print_banner("Edge Packing & Deterministic Citation Check")
    packed = RANKED[0::2] + list(reversed(RANKED[1::2]))
    print("Packed order:", [k for k, _ in packed])
    block = "\n".join(f'<evidence id="{k}">{v}</evidence>' for k, v in packed)
    resp = call_llm(
        [{"role": "system", "content": 'Return JSON: {"answer":"...","citations":[{"id":"C1","quote":"exact substring"}]}'},
         {"role": "user", "content": f"{block}\n\nWhat is the annual refund window?"}],
        max_tokens=90,
        mock_fn=lambda m, _t: LLMResponse(json.dumps({"answer": "14 days [C1].", "citations": [{"id": "C1", "quote": "refunded within 14 days of purchase"}]}), estimate_messages_tokens(m), 0, 20, 13.0),
    )
    data = json.loads(strip_json_fences(resp.text))
    print(f"Answer={data['answer']} | Issues={verify_citations(data, dict(RANKED)) or 'NONE'}")


if __name__ == "__main__":
    main()
