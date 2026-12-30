"""Module 4 Demo 4: Observation Masking for Long Tool Trajectories.

Why this matters:
- In coding and debugging agents, bulky stale tool outputs (passed test suites, huge API payloads)
  consume most of the context budget and cause context rot long before hitting the window limit.

The catch:
- Deleting old tool observations outright erases what you already tried and leaves the model
  re-running redundant calls. Masking keeps a compact preview + retrievable `artifact_id` pointer
  for stale long outputs (>200 chars), while preserving the latest observation (`keep_recent=1`)
  verbatim.

Wrong vs. Right:
- Wrong: keeping every multi-KB tool output verbatim forever, or dropping old tool runs with zero trace.
- Right: masking stale large tool messages with `[MASKED ref=...]` pointers so details stay
  recoverable on demand.

What this demo does & what to look for:
- Prints token savings (`raw -> masked`), shows a sample masked pointer (`run_1`), and verifies the
  live LLM still identifies `test_checkout: TimeoutError` from the clean context.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, estimate_messages_tokens, print_banner, print_block, print_section, print_table


def mask_old(messages: list[dict], keep_recent: int = 1) -> list[dict]:
    t_idx = [i for i, m in enumerate(messages) if m.get("role") == "tool"]
    stale = set(t_idx[:-keep_recent]) if keep_recent > 0 else set(t_idx)
    return [
        {**m, "content": f"[MASKED ref={m.get('artifact_id', i)} ({len(m['content'])}c): {m['content'][:50].replace(chr(10), ' ')}...]"}
        if i in stale and len(m["content"]) > 200 else m
        for i, m in enumerate(messages)
    ]


def main() -> None:
    print_banner("Observation Masking for Long Tool Runs")
    msgs = [
        {"role": "system", "content": "Debugging helper."},
        {"role": "tool", "artifact_id": "run_1", "content": "PASS test_auth\n" * 60},
        {"role": "tool", "artifact_id": "run_2", "content": "PASS test_cart\n" * 60},
        {"role": "tool", "artifact_id": "run_3", "content": "FAIL test_checkout: TimeoutError"},
    ]
    masked = mask_old(msgs, keep_recent=1)
    print_section("Token Reduction")
    print_table(
        ["State", "est_tokens"],
        [
            ["Raw history", estimate_messages_tokens(msgs)],
            ["After masking", estimate_messages_tokens(masked)],
        ],
        ["<", ">"],
    )
    print_section("Observation Samples")
    print_block("Masked (run_1)", masked[1]["content"])
    print_block("Kept verbatim (run_3)", masked[3]["content"])
    resp = call_llm(
        [{"role": "user", "content": "\n".join(m["content"] for m in masked)}],
        max_tokens=30,
    )
    print_section("Live Query")
    print_block("LLM Answer", resp.text)


if __name__ == "__main__":
    main()
