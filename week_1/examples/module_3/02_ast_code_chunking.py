"""Module 3 Demo 2: AST-aware Python code chunking (never split mid-function)."""
from __future__ import annotations

import ast, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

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
    for ch in chunks:
        print(f"--- {ch['id']} ---\n{ch['text']}")
    resp = call_llm(
        [{"role": "user", "content": f"{chunks[1]['text']}\n\nWhat discount do VIP customers get?"}],
        max_tokens=40, mock_fn=lambda m, _t: LLMResponse("VIP customers get a 15% discount.", estimate_messages_tokens(m), 0, 8, 12.0),
    )
    print(f"LLM Answer: {resp.text}")


if __name__ == "__main__":
    main()
