"""Exercise 4.5: Use deepcopy in ContextCheckpoint.fork() so trials never mutate parent state."""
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
    print("PASS: speculative fork isolated cleanly.")


if __name__ == "__main__":
    main()
