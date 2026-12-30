"""Module 3 Demo 1: Structure-Aware Chunking with Breadcrumb Headers.

Why this matters:
- Most "LLM hallucinations" in RAG are actually retrieval/chunking failures: slicing every N
  characters cuts rules off from their exceptions and leaves orphaned numbers with zero context.

The catch:
- Splitting cleanly along `##` headings still loses context if the chunk body alone says
  "Exceptions follow signed MSA terms" without telling search or the LLM which document, date,
  or plan type that sentence belongs to. Prepending a breadcrumb fixes both search and grounding.

Wrong vs. Right:
- Wrong: fixed-size character chunks that split mid-sentence and omit document/section provenance.
- Right: splitting on natural Markdown headings and prefixing `[Doc | Updated | Section]` to every
  chunk so each piece is self-contained.

What this demo does & what to look for:
- Prints each chunk with its breadcrumb header and sends only `Annual Plans` to the live LLM—notice
  how accurately the model answers the exception question from a single tiny chunk.
"""
from __future__ import annotations

import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_section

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
    print_section("Generated Chunks with Breadcrumbs")
    for i, ch in enumerate(chunks, 1):
        print_block(f"Chunk {i}", ch)
    resp = call_llm(
        [{"role": "system", "content": "Answer from the chunk only."},
         {"role": "user", "content": f"{chunks[1]}\n\nAre enterprise annual refunds standard?"}],
        max_tokens=60,
    )
    print_section("Query on Chunk 2")
    print_block("LLM Answer", resp.text)


if __name__ == "__main__":
    main()
