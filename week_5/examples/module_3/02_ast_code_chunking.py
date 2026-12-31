"""Module 3 Demo 2: AST-Aware Python Code Chunking.

Why this matters:
- Naive line/character chunking slices functions in half—separating signatures, branching logic,
  and return statements so neither retrieval nor code-generation models understand the code.

The catch:
- Syntax-aware chunking (`ast`) preserves complete functions/classes with zero guessing. Just note
  a production caveat: `ast.walk(tree)` visits nested methods/classes too, so real code indexers
  either iterate top-level nodes or deduplicate and attach class names + key imports.

Wrong vs. Right:
- Wrong: splitting Python files every 40 lines with no file path or symbol ID.
- Right: parsing complete AST definitions tagged with `file_path:symbol_name` provenance.

What this demo does & what to look for:
- Extracts both functions cleanly with `# File: billing/pricing.py` headers and asks the live LLM
  to read the VIP discount straight from the `charge_customer` chunk.
"""
from __future__ import annotations

import ast, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_section

SAMPLE_CODE = '''
def calculate_tax(amount: float, rate: float = 0.08) -> float:
    return round(amount * rate, 2)

def charge_customer(amount: float, is_vip: bool) -> float:
    subtotal = amount * (0.85 if is_vip else 1.0)
    return round(subtotal + calculate_tax(subtotal), 2)
'''.strip()


def chunk_python(source: str, file_path: str) -> list[dict]:
    tree, lines, out = ast.parse(source), source.splitlines(), []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            snippet = "\n".join(lines[node.lineno - 1 : node.end_lineno])
            out.append({"id": f"{file_path}:{node.name}", "text": f"# File: {file_path}\n{snippet}"})
    return out


def main() -> None:
    print_banner("AST-Aware Code Chunking")
    chunks = chunk_python(SAMPLE_CODE, "billing/pricing.py")
    print_section("Extracted AST Chunks")
    for ch in chunks:
        print_block(ch["id"], ch["text"])
    resp = call_llm(
        [{"role": "user", "content": f"{chunks[1]['text']}\n\nWhat discount do VIP customers get?"}],
        max_tokens=100,
    )
    print_section("Query on charge_customer")
    print_block("LLM Answer", resp.text)


if __name__ == "__main__":
    main()
