"""Module 3 Demo 1: Markdown structure-aware chunking with breadcrumb headers."""
from __future__ import annotations

import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

POLICY_DOC = """## Monthly Plans
Monthly plans may be refunded within 7 days of initial billing.

## Annual Plans
Annual plans qualify for prorated refunds within 14 days of purchase.
Exceptions: enterprise custom contracts follow signed MSA terms.

## Add-Ons
One-time consulting add-ons are non-refundable once delivered.
"""


def chunk_markdown(doc_title: str, updated: str, text: str) -> list[str]:
    chunks = []
    for part in re.split(r"(?=^##\s+)", text.strip(), flags=re.MULTILINE):
        part = part.strip()
        if not part:
            continue
        lines = part.splitlines()
        heading = lines[0].lstrip("#").strip()
        body = "\n".join(lines[1:]).strip()
        chunks.append(f"[Doc: {doc_title} | Updated: {updated} | Section: {heading}]\n{body}")
    return chunks


def main() -> None:
    print_banner("Structure Chunking + Breadcrumbs")
    chunks = chunk_markdown("Refund Policy v4", "2026-10-01", POLICY_DOC)
    for i, ch in enumerate(chunks, 1):
        print(f"Chunk {i}: {ch.replace(chr(10), ' | ')}")
    resp = call_llm(
        [{"role": "system", "content": "Answer from the chunk only."},
         {"role": "user", "content": f"{chunks[1]}\n\nAre enterprise annual refunds standard?"}],
        max_tokens=60,
        mock_fn=lambda m, _t: LLMResponse("No, enterprise contracts follow signed MSA terms (Annual Plans).", estimate_messages_tokens(m), 0, 11, 14.0),
    )
    print(f"LLM Answer: {resp.text}")


if __name__ == "__main__":
    main()
