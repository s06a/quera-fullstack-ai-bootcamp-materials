"""Module 4 Demo 6: Context checkpointing, speculative forking, and rollback."""
from __future__ import annotations

import sys
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner


@dataclass
class ContextCheckpoint:
    checkpoint_id: str
    pinned: dict
    messages: list[dict[str, str]]

    def fork(self, new_id: str) -> "ContextCheckpoint":
        return ContextCheckpoint(new_id, deepcopy(self.pinned), deepcopy(self.messages))


def main() -> None:
    print_banner("Branching & Rollback ('Git for Context')")
    base = ContextCheckpoint("cp_1", {"goal": "Fix deadlock"}, [{"role": "user", "content": "Reproduced."}])
    a = base.fork("branch_a")
    a.messages.append({"role": "assistant", "content": "FAILED giant log " * 20})
    b = base.fork("branch_b")
    b.messages.append({"role": "assistant", "content": "PASSED: consistent lock order."})
    base.messages.append({"role": "assistant", "content": "Merged branch_b: consistent lock order."})
    resp = call_llm(
        [{"role": "user", "content": f"History={base.messages}\nSummarize resolution."}], max_tokens=30,
        mock_fn=lambda m, _t: LLMResponse("Fixed with consistent lock ordering; dead branch discarded.", estimate_messages_tokens(m), 0, 10, 12.0),
    )
    print(f"Main msgs={len(base.messages)} | branch_a discarded | LLM={resp.text}")


if __name__ == "__main__":
    main()
