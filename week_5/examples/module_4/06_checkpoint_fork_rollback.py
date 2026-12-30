"""Module 4 Demo 6: Context Checkpointing, Forking & Rollback ('Git for Context').

Why this matters:
- Linear chat threads let dead-end debugging experiments pollute working context with thousands of
  tokens of failed logs and wrong hypotheses that bias later turns.

The catch:
- A naive fork that shares mutable Python list/dict references (`self.messages`, `self.pinned`)
  silently corrupts the parent checkpoint the moment a trial branch appends a message or rule.
  Always isolate forks with `deepcopy` (or immutable snapshots).

Wrong vs. Right:
- Wrong: running risky trial attempts directly inside the main conversation history, or using
  shallow copies on `fork()`.
- Right: deep-copying checkpoints into isolated branches, discarding failures (`branch_a`), and
  merging only the concise winning conclusion (`branch_b`) back onto `base`.

What this demo does & what to look for:
- Forks `base` into `branch_a` (giant failed log, discarded) and `branch_b` (succeeded), then asks
  the live LLM to summarize the clean 2-message `base` history.
"""
from __future__ import annotations

import sys
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_block, print_section, print_table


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
        [{"role": "user", "content": f"History={base.messages}\nSummarize resolution."}],
        max_tokens=40,
    )
    print_section("Branch Summary")
    print_table(
        ["Checkpoint", "Messages", "Outcome"],
        [
            [a.checkpoint_id, len(a.messages), "discarded (noisy failure)"],
            [b.checkpoint_id, len(b.messages), "merged summary"],
            [base.checkpoint_id, len(base.messages), "clean main branch"],
        ],
        ["<", ">", "<"],
    )
    print_section("Resolution")
    print_block("LLM Summary", resp.text)


if __name__ == "__main__":
    main()
