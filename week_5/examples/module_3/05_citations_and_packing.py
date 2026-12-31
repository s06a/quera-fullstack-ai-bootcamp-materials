"""Module 3 Demo 5: Edge-Biased Evidence Packing & Deterministic Citation Checks.

Why this matters:
- Users trust answers backed by short IDs (`C1`, `C2`), yet LLMs frequently attach real IDs to
  paraphrased, altered, or fabricated quotes.

The catch:
- Two subtle traps:
  1. Checking that an ID exists and a quote is verbatim catches fabricated IDs and misquotes for
     free, though a model can still draw a wrong conclusion *from* a real quote—pair with evals.
  2. Edge packing (`C1 -> C3 -> C4 -> C2`) helps fight *lost in the middle* on independent
     snippets, but do NOT reorder chronological logs or conversations where time order carries
     meaning.

Wrong vs. Right:
- Wrong: trusting `[C1]` strings blindly, accepting empty quotes, or packing top-ranked chunks
  in middle slots.
- Right: short stable `<evidence id="...">` tags, edge-biased packing for independent facts, and
  deterministic `verify_citations()` post-checks.

What this demo does & what to look for:
- Prints the reordered pack, requests raw JSON with verbatim quotes, and reports
  `Citation check: NONE (verbatim verified)` only when at least one citation is present and every
  cited ID and non-empty quote exists verbatim in `RANKED`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape, quoteattr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import (
    call_llm,
    format_status,
    print_banner,
    print_block,
    print_json,
    print_kv,
    print_section,
    strip_json_fences,
)

EvidenceItem = tuple[str, str]

RANKED: list[EvidenceItem] = [
    ("C1", "Annual plans may be refunded within 14 days of purchase."),
    ("C2", "Monthly plans may be refunded within 7 days of initial billing."),
    ("C3", "Enterprise contracts follow custom MSA refund clauses."),
    ("C4", "Support hours are 09:00-18:00 UTC Monday to Friday."),
]

QUESTION = "What is the annual refund window?"

SYSTEM_PROMPT = (
    "Answer using only the provided <evidence> tags. "
    "Return raw JSON only (no Markdown fences) with this exact schema:\n"
    '{"answer":"...","citations":[{"id":"C1","quote":"exact verbatim substring"}]}'
)


def pack_edge_biased(items: list[EvidenceItem]) -> list[EvidenceItem]:
    """Place the highest-ranked items at the start and end to counter lost-in-the-middle.

    Example: [C1, C2, C3, C4] -> [C1, C3, C4, C2]
             [C1, C2, C3, C4, C5] -> [C1, C3, C5, C4, C2]

    Use only for independent snippets, never for chronological logs or dialogues.
    """
    return items[0::2] + list(reversed(items[1::2]))


def format_evidence_block(items: list[EvidenceItem]) -> str:
    """Format evidence snippets as XML-style tags with stable IDs."""
    return "\n".join(
        f"<evidence id={quoteattr(cid)}>{escape(text)}</evidence>"
        for cid, text in items
    )


def verify_citations(
    output: Any,
    source_map: dict[str, str],
    *,
    require_citations: bool = True,
) -> list[str]:
    """Deterministically verify that cited IDs exist and quotes are verbatim substrings."""
    if not isinstance(output, dict):
        return ["Model output must be a JSON object"]

    citations = output.get("citations")
    if not isinstance(citations, list):
        return ["Field 'citations' must be a list"]

    if require_citations and not citations:
        return ["No citations provided"]

    errs: list[str] = []
    for idx, citation in enumerate(citations, start=1):
        if not isinstance(citation, dict):
            errs.append(f"Citation #{idx}: expected an object with 'id' and 'quote'")
            continue

        cid = citation.get("id")
        quote = citation.get("quote")

        if not isinstance(cid, str) or not cid.strip():
            errs.append(f"Citation #{idx}: missing or invalid ID")
            continue

        if cid not in source_map:
            errs.append(f"Citation #{idx}: unknown ID {cid!r}")
            continue

        if not isinstance(quote, str) or not quote.strip():
            errs.append(f"Citation #{idx}: missing or empty quote for {cid}")
            continue

        if quote not in source_map[cid]:
            errs.append(f"Citation #{idx}: non-verbatim quote for {cid}: {quote!r}")

    return errs


def main() -> None:
    print_banner("Edge Packing & Deterministic Citation Check")

    source_map = dict(RANKED)
    packed = pack_edge_biased(RANKED)
    evidence_block = format_evidence_block(packed)

    print_section("Evidence Packing")
    print_kv("Original order", " -> ".join(cid for cid, _ in RANKED))
    print_kv("Packed order", " -> ".join(cid for cid, _ in packed))

    resp = call_llm(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"{evidence_block}\n\n{QUESTION}"},
        ],
        max_tokens=250,
    )

    print_section("Grounded Output & Verification")
    try:
        data = json.loads(strip_json_fences(resp.text))
    except json.JSONDecodeError as exc:
        print_kv("Citation check", format_status(False, "", f"Invalid JSON ({exc.msg})"))
        print_block("Raw response", resp.text)
        return

    answer = data.get("answer") if isinstance(data, dict) else None
    issues = verify_citations(data, source_map)

    if not isinstance(answer, str) or not answer.strip():
        issues.insert(0, "Missing or empty 'answer' field")
        answer_display = "(missing)"
    else:
        answer_display = answer

    print_block("Answer", answer_display)
    print_json("Citations", data.get("citations", []) if isinstance(data, dict) else [])
    print_kv(
        "Citation check",
        format_status(not issues, "NONE (verbatim verified)", f"{len(issues)} issue(s)"),
    )
    for issue in issues:
        print_kv("  Issue", issue)


if __name__ == "__main__":
    main()