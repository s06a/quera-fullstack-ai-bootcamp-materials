"""Module 5 Demo 1: Concise, high-signal tool schemas vs. vague bloated schemas."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, count_tokens_approx, estimate_messages_tokens, print_banner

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
    print(f"Vague tokens={count_tokens_approx(json.dumps(VAGUE_SCHEMA))} vs High-signal tokens={count_tokens_approx(json.dumps(HIGH_SIGNAL_SCHEMA))}")
    resp = call_llm(
        [{"role": "user", "content": "Look up recent orders for alex@acme.com (max 5)."}],
        tools=[HIGH_SIGNAL_SCHEMA], max_tokens=80,
        mock_fn=lambda m, _t: LLMResponse(
            "", estimate_messages_tokens(m), 0, 14, 15.0,
            tool_calls=[{"function": {"name": "search_orders", "arguments": '{"email":"alex@acme.com","limit":5}'}}],
        ),
    )
    print(f"Tool call: {resp.tool_calls or resp.text}")


if __name__ == "__main__":
    main()
