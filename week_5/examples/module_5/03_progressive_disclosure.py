"""Module 5 Demo 3: Progressive Disclosure / Lazy Tool Loading.

Why this matters:
- Exposing 50-100 enterprise tool schemas on every turn explodes startup token cost, degrades
  attention, and exposes admin tools to workflows that only need read-only lookups.

The catch:
- Tradeoff with KV caching: changing the active tool list on *every single turn* breaks prefix
  caching! Use lazy discovery when catalogs are huge, or keep small stable domain toolsets per
  mode (e.g., "billing mode") when prefix-cache hit rate dominates.

Wrong vs. Right:
- Wrong: stuffing all 20 (or 100) tool definitions into every request unconditionally.
- Right: searching a registry (`find_tools`) to load only the top relevant capabilities on demand.

What this demo does & what to look for:
- Prints the token drop from `All 20 tools` to `Lazy 2`, shows which 2 tools loaded, and confirms
  the live LLM immediately picks `jira.create_issue` from that tiny subset.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, count_tokens_approx, print_banner, print_block, print_kv, print_section, print_table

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
    print_section("Tool Catalog Budget")
    print_table(
        ["Strategy", "Tools Loaded", "est_tokens"],
        [
            ["Full registry", len(REGISTRY), count_tokens_approx(json.dumps(REGISTRY))],
            ["Progressive disclosure", len(loaded), count_tokens_approx(json.dumps(loaded))],
        ],
        ["<", ">", ">"],
    )
    print_kv("Loaded tools", ", ".join(t["name"] for t in loaded))
    resp = call_llm(
        [{"role": "user", "content": f"Tools: {loaded}\nTask: file a high-severity bug."}],
        max_tokens=40,
    )
    print_section("Live Selection")
    print_block("LLM Plan", resp.text)


if __name__ == "__main__":
    main()
