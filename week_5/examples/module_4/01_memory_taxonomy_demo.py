"""Module 4 Demo 1: Four-Layer Memory Taxonomy Assembly.

Why this matters:
- Dumping every note, transcript, and runbook into one giant "memory" table causes stale facts,
  bloated prompts, and missing operational nuance across long-running apps.

The catch:
- RAG asks "What exists in the world?" while Memory asks "What have we done, learned, and committed
  to over time?" Each layer has its own lifespan and trigger:
  * Working: this single call's desk/RAM (the assembled message list).
  * Semantic: stable structured facts (`python=3.12`).
  * Episodic: timestamped past events/incidents (`2026-12-18` staging timeout).
  * Procedural: versioned runbooks loaded on demand.

Wrong vs. Right:
- Wrong: replaying raw chat history forever as your only "memory" store.
- Right: storing semantic, episodic, and procedural memory separately and assembling only the
  relevant slice into working context.

What this demo does & what to look for:
- Assembles all three persistent layers into the system message and asks the live LLM how to run
  tonight's migration—notice it weaves together staging dry-run, `lock_timeout=5s`, and `batch=500`.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_kv, print_section

SEMANTIC = {"python": "3.12", "test_cmd": "pytest -q", "tz": "America/New_York"}
EPISODIC = "2026-12-18: Staging migration hit lock timeout; batch_size=500 fixed it."
PROCEDURAL = "Runbook[db_migration]: 1) dry-run staging 2) lock_timeout=5s 3) batch=500."


def main() -> None:
    print_banner("Four-Layer Memory Taxonomy Assembly")
    mem = f"Semantic: {SEMANTIC}\nEpisodic: {EPISODIC}\nProcedural: {PROCEDURAL}"
    resp = call_llm(
        [{"role": "system", "content": mem}, {"role": "user", "content": "How should we run tonight's migration?"}],
        max_tokens=70,
    )
    print_section("Assembled Memory Layers")
    print_kv("Semantic", SEMANTIC)
    print_kv("Episodic", EPISODIC)
    print_kv("Procedural", PROCEDURAL)
    print_section("Tonight's Migration Plan")
    print_block("LLM Plan", resp.text)


if __name__ == "__main__":
    main()
