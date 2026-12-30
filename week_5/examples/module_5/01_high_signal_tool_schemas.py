"""Module 5 Demo 1: High-Signal Tool Schemas vs. Bloated Vague Schemas.

Why this matters:
- Every active tool schema is sent and billed on EVERY turn even when the tool is never called.
  Dozens of bloated schemas quietly burn thousands of tokens and cause wrong tool/arg selection.

The catch:
- Developers focus only on the system prompt while ignoring tool schemas—even though tool schemas
  *are* part of your prompt! A vague `data: dict` forces the model to guess keys, and omitting a
  `limit` ceiling lets one careless call dump 5,000 rows into context.

Wrong vs. Right:
- Wrong (`VAGUE_SCHEMA`): repetitive generic prose, vague name, untyped free-form `data` dict.
- Right (`HIGH_SIGNAL_SCHEMA`): states purpose + side effect (`Read-only`), disambiguates lookalike
  tools (`Use get_order_details...`), gives concrete format examples, and bounds `limit <= 20`.

What this demo does & what to look for:
- Compares token counts of both schemas, then calls the live LLM with `HIGH_SIGNAL_SCHEMA`—note
  that tool calls come back in `resp.tool_calls` (with `resp.text` often empty).
"""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, count_tokens_approx, print_banner, print_block, print_json, print_section, print_table

VAGUE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "update_or_get_item_v2",
        "description": "General helper endpoint for items across internal services. " * 12,
        "parameters": {"type": "object", "properties": {"data": {"type": "object"}}},
    },
}
HIGH_SIGNAL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "search_orders",
        "description": "Find customer orders by email or order_id. Read-only. Use get_order_details for line items.",
        "parameters": {
            "type": "object",
            "properties": {
                "email": {"type": "string", "description": "Exact email, e.g. 'alex@acme.com'"},
                "order_id": {"type": "string", "description": "Format ORD-12345"},
                "limit": {"type": "integer", "default": 5, "maximum": 20},
            },
        },
    },
}


def main() -> None:
    print_banner("High-Signal Tool Schemas")
    print_section("Schema Token Cost")
    print_table(
        ["Schema", "est_tokens"],
        [
            ["Vague (update_or_get_item_v2)", count_tokens_approx(json.dumps(VAGUE_SCHEMA))],
            ["High-signal (search_orders)", count_tokens_approx(json.dumps(HIGH_SIGNAL_SCHEMA))],
        ],
        ["<", ">"],
    )
    resp = call_llm(
        [{"role": "user", "content": "Look up recent orders for alex@acme.com (max 5)."}],
        tools=[HIGH_SIGNAL_SCHEMA],
        max_tokens=80,
    )
    print_section("Live Tool Selection")
    if resp.tool_calls:
        print_json("Tool Calls", resp.tool_calls)
    else:
        print_block("Reply", resp.text)


if __name__ == "__main__":
    main()
