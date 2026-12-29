"""Module 5 Demo 4: Compacting fat stack traces & projecting REST payloads."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, count_tokens_approx, estimate_messages_tokens, print_banner


def compact_trace(log_text: str, log_id: str, max_lines: int = 20) -> str:
    lines = log_text.splitlines()
    if len(lines) <= max_lines:
        return log_text
    head, tail = lines[:5], lines[-8:]
    hits = [ln for ln in lines[5:-8] if any(k in ln for k in ("Error:", "Exception:", "FAIL "))][:4]
    return "\n".join([*head, f"... [{len(lines)-len(head)-len(tail)-len(hits)} omitted; full={log_id}] ...", *hits, *tail])


def project_order(o: dict) -> dict:
    return {"order_id": o["id"], "status": o["status"], "total_usd": o["total_cents"] / 100, "items": len(o["items"])}


def main() -> None:
    print_banner("Stack Trace Compaction & Field Projection")
    raw = "\n".join(["pytest start"] + [f"DEBUG frame_{i} ok" for i in range(95)] + ["FAIL test_charge", "TimeoutError: stripe >5s"])
    comp = compact_trace(raw, "log_904")
    fat = {"id": "ORD-42", "status": "paid", "total_cents": 4900, "items": [{"sku": "PRO"}], **{f"meta_{i}": f"v_{i}" for i in range(25)}}
    proj = project_order(fat)
    print(f"Log tok: {count_tokens_approx(raw)} -> {count_tokens_approx(comp)} | Order tok: {count_tokens_approx(json.dumps(fat))} -> {count_tokens_approx(json.dumps(proj))}")
    resp = call_llm(
        [{"role": "user", "content": f"Diagnose:\n{comp}\nOrder={proj}"}], max_tokens=40,
        mock_fn=lambda m, _t: LLMResponse("test_charge hit Stripe TimeoutError (>5s).", estimate_messages_tokens(m), 0, 8, 12.0),
    )
    print(f"LLM: {resp.text}")


if __name__ == "__main__":
    main()
