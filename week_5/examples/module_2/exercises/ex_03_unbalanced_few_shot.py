"""Exercise 2.3: Fix Label Imbalance & Spurious Bias in Few-Shot Examples.

Why this matters:
- Few-shot examples silently teach prior probabilities and shortcut cues. Skewed examples cause
  missed polite outages (false negatives) and false-alarm escalations on excited feedback.

The catch:
- Even after balancing counts (2 `URGENT`, 2 `NORMAL`), if every `URGENT` input still uses `!` and
  every `NORMAL` input lacks `!`, the model can still latch onto punctuation as a fake feature.

Wrong (current bug) vs. Right (expected fix):
- Wrong: 3 shouting `URGENT` examples with `!!!` and 1 calm `NORMAL` example.
- Right: equal counts (`URGENT == NORMAL >= 2`), at least one calm `URGENT` example (no `!`),
  and at least one excited `NORMAL` example (with `!`).

What you should understand & how to verify:
- Good few-shot sets break accidental correlations instead of reinforcing stereotypes.
- Run this script: assertions check both balanced counts and the two counter-correlation examples.
"""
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
    print(
        f"\n  ✓ PASS  Exercise 2.3: Balanced Few-Shot Set\n"
        f"  {'─' * 52}\n"
        f"    label_counts : {dict(c)}\n"
        f"    counter_ex   : calm URGENT + excited NORMAL present"
    )


if __name__ == "__main__":
    main()
