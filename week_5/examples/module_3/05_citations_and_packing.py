"""Module 3 Demo 5: Edge-Biased Evidence Packing & Deterministic Citation Checks.

Why this matters:
- Users trust answers backed by short IDs (`C1`, `C2`), yet LLMs frequently attach real IDs to
  paraphrased, altered, or fabricated quotes.

The catch:
- Two subtle traps:
  1. Checking that an ID exists and a quote is verbatim catches fabricated IDs and misquotes for
     free, though a model can still draw a wrong conclusion *from* a real quote—pair with evals.
  2. Edge packing (`[C1, C3, C4, C2]`) helps fight *lost in the middle* on independent snippets,
     but do NOT reorder chronological logs or conversations where time order carries meaning.

Wrong vs. Right:
- Wrong: trusting `[C1]` strings blindly or packing top-ranked chunks in arbitrary middle slots.
- Right: short stable `<evidence id="...">` tags, edge-biased packing for independent facts, and
  deterministic `verify_citations()` post-checks.

What this demo does & what to look for:
- Prints the reordered pack, requests JSON with verbatim quotes, and reports `Issues=NONE` only
  when every cited ID and quote substring exists verbatim in `RANKED`.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_block, print_json, print_kv, print_section, strip_json_fences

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
    print_section("Evidence Packing")
    print_kv("Packed order", " -> ".join(k for k, _ in packed))
    block = "\n".join(f'<evidence id="{k}">{v}</evidence>' for k, v in packed)
    resp = call_llm(
        [{"role": "system", "content": 'Return raw JSON only (no Markdown fences): {"answer":"...","citations":[{"id":"C1","quote":"exact verbatim substring"}]}'},
         {"role": "user", "content": f"{block}\n\nWhat is the annual refund window?"}],
        max_tokens=150,
    )
    data = json.loads(strip_json_fences(resp.text))
    issues = verify_citations(data, dict(RANKED))
    print_section("Grounded Output & Verification")
    print_block("Answer", data["answer"])
    print_json("Citations", data.get("citations", []))
    print_kv("Citation check", format_status(not issues, "NONE (verbatim verified)", f"{len(issues)} issue(s)"))
    for issue in issues:
        print_kv("  Issue", issue)


if __name__ == "__main__":
    main()
