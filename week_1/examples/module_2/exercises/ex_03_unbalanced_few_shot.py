"""Exercise 2.3: Balance URGENT/NORMAL labels and break the spurious '!' correlation."""
from __future__ import annotations

from collections import Counter

FEW_SHOT_EXAMPLES = [
    {"input": "APP CRASHED!!! ASAP", "label": "URGENT"},
    {"input": "CHECKOUT BROKEN!!!", "label": "URGENT"},
    {"input": "DB DOWN!!!", "label": "URGENT"},
    {"input": "Change theme?", "label": "NORMAL"},
]


def main() -> None:
    c = Counter(e["label"] for e in FEW_SHOT_EXAMPLES)
    assert c["URGENT"] == c["NORMAL"] >= 2, f"FAIL: unbalanced labels {dict(c)}"
    assert any(e["label"] == "URGENT" and "!" not in e["input"] for e in FEW_SHOT_EXAMPLES), "FAIL: add calm URGENT."
    assert any(e["label"] == "NORMAL" and "!" in e["input"] for e in FEW_SHOT_EXAMPLES), "FAIL: add excited NORMAL."
    print(f"PASS: balanced few-shot set {dict(c)}.")


if __name__ == "__main__":
    main()
