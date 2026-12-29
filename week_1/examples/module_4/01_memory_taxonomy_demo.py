"""Module 4 Demo 1: Working, Episodic, Semantic, and Procedural memory assembly."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

SEMANTIC = {"python": "3.12", "test_cmd": "pytest -q", "tz": "America/New_York"}
EPISODIC = "2026-12-18: Staging migration hit lock timeout; batch_size=500 fixed it."
PROCEDURAL = "Runbook[db_migration]: 1) dry-run staging 2) lock_timeout=5s 3) batch=500."


def main() -> None:
    print_banner("Four-Layer Memory Taxonomy Assembly")
    mem = f"Semantic: {SEMANTIC}\nEpisodic: {EPISODIC}\nProcedural: {PROCEDURAL}"
    resp = call_llm(
        [{"role": "system", "content": mem}, {"role": "user", "content": "How should we run tonight's migration?"}],
        max_tokens=70, mock_fn=lambda m, _t: LLMResponse("Dry-run on staging with lock_timeout=5s and batch_size=500.", estimate_messages_tokens(m), 0, 14, 14.0),
    )
    print(f"{mem}\n\nLLM Plan: {resp.text}")


if __name__ == "__main__":
    main()
