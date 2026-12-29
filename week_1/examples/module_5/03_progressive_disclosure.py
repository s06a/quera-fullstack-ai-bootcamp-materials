"""Module 5 Demo 3: Progressive disclosure / lazy MCP-style capability loading."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, count_tokens_approx, estimate_messages_tokens, print_banner

REGISTRY = [{"name": f"svc_{i}.op_{i}", "desc": f"Internal legacy helper endpoint {i}."} for i in range(18)] + [
    {"name": "jira.create_issue", "desc": "Create a Jira bug ticket with title, project, and severity. Write."},
    {"name": "billing.get_invoice", "desc": "Fetch invoice summary by customer_id. Read-only."},
]


def find_tools(query: str, max_results: int = 2) -> list[dict]:
    words = set(query.lower().split())
    return sorted(REGISTRY, key=lambda t: sum(w in (t["name"] + " " + t["desc"]).lower() for w in words), reverse=True)[:max_results]


def main() -> None:
    print_banner("Progressive Disclosure Tool Registry")
    loaded = find_tools("create jira bug ticket", 2)
    print(f"All {len(REGISTRY)} tools={count_tokens_approx(json.dumps(REGISTRY))} tok vs Lazy 2={count_tokens_approx(json.dumps(loaded))} tok")
    print(f"Loaded: {[t['name'] for t in loaded]}")
    resp = call_llm(
        [{"role": "user", "content": f"Tools: {loaded}\nTask: file a high-severity bug."}], max_tokens=40,
        mock_fn=lambda m, _t: LLMResponse("Use jira.create_issue with severity='high'.", estimate_messages_tokens(m), 0, 9, 12.0),
    )
    print(f"LLM plan: {resp.text}")


if __name__ == "__main__":
    main()
