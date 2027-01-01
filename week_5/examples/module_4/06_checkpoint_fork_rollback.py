"""Module 4 Demo 6: Context Checkpointing, Forking & Rollback ('Git for Context').

What this demo shows:
If an AI agent tries risky debugging ideas inside a single linear chat history,
dead-end failures fill the context window with noisy logs and wrong hypotheses
that confuse later turns.

How this demo fixes it:
1. Save a clean checkpoint (`cp_1`) before experimenting.
2. Fork into isolated branches (`branch_a`, `branch_b`) using `deepcopy`:
   - Without `deepcopy`, both branches would share the same Python `list` and
     `dict` objects as `base`, silently corrupting `base` on every append/edit.
3. Discard the noisy failed branch (`branch_a`).
4. Merge only the short, winning conclusion from `branch_b` back into `base`.
   That keeps `base` small, clean, and unbiased for the next LLM call.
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
    pinned: dict[str, str]
    messages: list[dict[str, str]]

    def fork(self, new_id: str) -> "ContextCheckpoint":
        # deepcopy creates independent copies of BOTH `pinned` (dict) and
        # `messages` (list of dicts) so edits on a branch never mutate `base`.
        return ContextCheckpoint(
            checkpoint_id=new_id,
            pinned=deepcopy(self.pinned),
            messages=deepcopy(self.messages),
        )


def total_chars(messages: list[dict[str, str]]) -> int:
    """Count total text characters across all messages in a checkpoint."""
    return sum(len(msg["content"]) for msg in messages)


def main() -> None:
    print_banner("Branching & Rollback ('Git for Context')")

    # -------------------------------------------------------------------------
    # Step 1: Save a clean baseline checkpoint before trying risky ideas
    # -------------------------------------------------------------------------
    base = ContextCheckpoint(
        checkpoint_id="cp_1",
        pinned={"goal": "Fix deadlock"},
        messages=[{"role": "user", "content": "Reproduced."}],
    )

    print_section("Step 1: Save Clean Base Checkpoint")
    print(f"  Checkpoint ID : {base.checkpoint_id}")
    print(f"  Pinned rules  : {base.pinned}")
    print(f"  Messages      : {len(base.messages)} ({total_chars(base.messages)} chars)")

    # -------------------------------------------------------------------------
    # Step 2: Fork into two isolated trial branches
    # -------------------------------------------------------------------------
    # Failed experiment: adds a wrong hypothesis and a huge noisy error log.
    branch_a = base.fork("branch_a")
    branch_a.pinned["hypothesis"] = "blame network timeout"
    branch_a.messages.append({"role": "assistant", "content": "FAILED giant log " * 20})

    # Winning experiment: finds the real fix with a concise result.
    branch_b = base.fork("branch_b")
    branch_b.pinned["hypothesis"] = "inconsistent lock order"
    branch_b.messages.append({"role": "assistant", "content": "PASSED: consistent lock order."})

    # Verify that deepcopy kept `base` completely untouched by either branch.
    isolated = (len(base.messages) == 1) and ("hypothesis" not in base.pinned)

    print_section("Step 2: Fork & Prove Isolation (Why deepcopy Matters)")
    print("  Both branches edited `pinned` and appended to `messages`.")
    print(f"  Base pinned after forks   : {base.pinned}")
    print(f"  Base messages after forks : {len(base.messages)} ({total_chars(base.messages)} chars)")
    print(f"  Base stayed isolated?     : {'YES (deepcopy worked)' if isolated else 'NO (corrupted!)'}")

    # -------------------------------------------------------------------------
    # Step 3: Discard the failure and merge only the winning summary into base
    # -------------------------------------------------------------------------
    base.messages.append(
        {"role": "assistant", "content": "Merged branch_b: consistent lock order."}
    )

    print_section("Step 3: Discard Noise & Merge Only the Winner")
    print("  branch_a is thrown away completely; only a 1-line summary enters cp_1.\n")
    print_table(
        ["Checkpoint", "Messages", "Text Chars", "Pinned Keys", "Outcome"],
        [
            [
                branch_a.checkpoint_id,
                len(branch_a.messages),
                total_chars(branch_a.messages),
                len(branch_a.pinned),
                "discarded (noisy failure + wrong hypothesis)",
            ],
            [
                branch_b.checkpoint_id,
                len(branch_b.messages),
                total_chars(branch_b.messages),
                len(branch_b.pinned),
                "winner (summary merged to cp_1)",
            ],
            [
                base.checkpoint_id,
                len(base.messages),
                total_chars(base.messages),
                len(base.pinned),
                "clean main branch (sent to LLM)",
            ],
        ],
        ["<", ">", ">", ">", "<"],
    )

    # -------------------------------------------------------------------------
    # Step 4: Ask the LLM to summarize using ONLY the clean base history
    # -------------------------------------------------------------------------
    print_section("Step 4: Summarize the Clean Main Branch")
    clean_history = "\n".join(f"- {m['role']}: {m['content']}" for m in base.messages)
    print_block("Exact History Sent to LLM (No Failed Logs!)", clean_history)

    prompt = (
        "Based only on this clean checkpoint history, summarize the resolution "
        "in 1-2 short sentences.\n"
        f"{clean_history}"
    )
    resp = call_llm([{"role": "user", "content": prompt}], max_tokens=60)
    print_block("LLM Summary", resp.text)

    print_section("Key Takeaway")
    print("  • Always deepcopy BOTH mutable dicts (`pinned`) and lists (`messages`) on fork().")
    print("  • Dead-end logs stay trapped in discarded branches and never waste context tokens.")
    print("  • Merging only the winning conclusion keeps the main branch short and unbiased.")


if __name__ == "__main__":
    main()