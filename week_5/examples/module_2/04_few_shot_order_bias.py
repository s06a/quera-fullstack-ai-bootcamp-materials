"""Module 2 Demo 4: Few-Shot Label Balance & Spurious Correlations.

Why this matters:
- Few-shot examples define the decision boundary much more strongly than prose adjectives. Biased
  examples silently break classification on polite outages or enthusiastic routine messages.

The catch:
- Models learn accidental surface patterns in your examples—here, `BIASED` pairs every `URGENT`
  example with ALL CAPS + `!!!` and makes the lone `NORMAL` example polite. Even if a strong
  model still catches this obvious outage query, skewed examples systematically misclassify
  borderline tickets in production.

Wrong vs. Right:
- Wrong (`BIASED`): 3 shouting `URGENT` examples vs. 1 polite `NORMAL` example.
- Right (`BALANCED`): equal class counts, calm `URGENT` examples, and excited `NORMAL` examples
  (`Love the UI!!!`) to break the fake punctuation correlation.

What this demo does & what to look for:
- Prints label counts alongside the live classification for both sets—always audit few-shot
  examples for class balance, length variety, and unintended keyword cues.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, print_banner, print_kv, print_section, print_table

BIASED = [("SERVER DOWN!!! ASAP", "URGENT"), ("PAYMENTS FAILING!!!", "URGENT"), ("LOGIN BROKEN!!!", "URGENT"), ("Change avatar?", "NORMAL")]
BALANCED = [("Checkout returns 500 for EU.", "URGENT"), ("Export CSV?", "NORMAL"), ("Love the UI!!!", "NORMAL"), ("Prod TLS expires in 20m.", "URGENT")]
QUERY = "Production API unreachable for 10 minutes. Kindly advise."


def main() -> None:
    print_banner("Few-Shot Balance & Spurious Correlations")
    print_section("Target Query")
    print_kv("Query", QUERY)
    rows = []
    for name, shots in [("BIASED", BIASED), ("BALANCED", BALANCED)]:
        txt = "\n".join(f"Input: {x}\nLabel: {y}" for x, y in shots)
        resp = call_llm(
            [{"role": "system", "content": "Classify URGENT or NORMAL only."}, {"role": "user", "content": f"{txt}\n\nInput: {QUERY}\nLabel:"}],
            max_tokens=10,
        )
        rows.append([name, dict(Counter(y for _, y in shots)), resp.text.strip()])
    print_section("Classification Results")
    print_table(["Few-Shot Set", "Label Counts", "Output"], rows, ["<", "<", "<"])


if __name__ == "__main__":
    main()
