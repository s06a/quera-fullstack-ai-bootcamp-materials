"""Exercise 4.5: Isolate Forked Checkpoints with `deepcopy`.

Why this matters:
- Speculative branching only works if failed attempts can be rolled back cleanly. Shared mutable
  references let a failed trial silently corrupt the parent checkpoint forever.

The catch:
- Even a shallow copy (`dict(self.pinned)` or `list(self.messages)`) is NOT enough here! Notice
  the test mutates a *nested* list (`t.pinned["rules"].append("bad")`)—shallow copies still share
  inner lists and dicts, so only `copy.deepcopy()` isolates them fully.

Wrong (current bug) vs. Right (expected fix):
- Wrong: `ContextCheckpoint(new_id, self.pinned, self.messages)` shares exact references.
- Right: `ContextCheckpoint(new_id, deepcopy(self.pinned), deepcopy(self.messages))`.

What you should understand & how to verify:
- Context rollback requires deep isolation of nested mutable state.
- Run this script: assertions confirm mutating `t.messages` and `t.pinned["rules"]` leaves parent
  `p` completely untouched.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ContextCheckpoint:
    checkpoint_id: str
    pinned: dict
    messages: list[dict[str, str]]

    def fork(self, new_id: str) -> "ContextCheckpoint":
        # BUG: shallow reference sharing mutates parent!
        return ContextCheckpoint(new_id, self.pinned, self.messages)


def main() -> None:
    p = ContextCheckpoint("cp_0", {"rules": ["safe"]}, [{"role": "user", "content": "Start"}])
    t = p.fork("trial")
    t.messages.append({"role": "assistant", "content": "FAILED"})
    t.pinned["rules"].append("bad")
    assert len(p.messages) == 1 and p.pinned["rules"] == ["safe"], "FAIL: parent checkpoint polluted!"
    print(
        f"\n  ✓ PASS  Exercise 4.5: Deep-Copied Checkpoint Fork\n"
        f"  {'─' * 52}\n"
        f"    parent_messages : {len(p.messages)} (untouched)\n"
        f"    parent_rules    : {p.pinned['rules']} (untouched)"
    )


if __name__ == "__main__":
    main()
