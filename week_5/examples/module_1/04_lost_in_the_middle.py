"""Module 1 Demo 4: Positional Bias & 'Lost in the Middle'.

Why this matters:
- Where a fact sits inside the prompt changes how strongly the model attends to it, even when the
  exact same tokens are present.

The catch:
- Advertised context length (e.g., 128k-200k tokens) is NOT a flat reliability guarantee. Recall
  typically follows a U-shaped curve (strong at start and end, weaker in the middle).
- Note when running: modern models often return `hit=True` for `middle` on this tiny 80-line
  (~1k-token) haystack. Do not assume positional bias is solved—the drop shows up sharply when
  distractors grow into tens of thousands of tokens or tasks require multi-hop reasoning.

Wrong vs. Right:
- Wrong: dumping critical rules or top-ranked evidence into the middle of long background logs.
- Right: placing immutable rules and highest-signal evidence near the edges (start/end), and
  dropping low-signal noise altogether.

What this demo does & what to look for:
- Places the exact same `NEEDLE` (`9443`) at `start`, `middle`, and `end` with identical
  `in_tokens`, showing how to benchmark positional sensitivity in your own task and scale.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_section, print_table

NEEDLE = "FACT: Project Falcon's failover port is 9443."


def main() -> None:
    print_banner("Positional Bias: Start vs. Middle vs. End")
    rows = []
    for pos in ("start", "middle", "end"):
        docs = [f"NOTE: cluster east-{i} disk=42% ok." for i in range(80)]
        idx = 0 if pos == "start" else (len(docs) // 2 if pos == "middle" else len(docs))
        docs.insert(idx, NEEDLE)
        msgs = [
            {"role": "system", "content": "Return the exact failover port number only."},
            {"role": "user", "content": "\n".join(docs) + "\n\nWhat is Project Falcon's failover port?"},
        ]
        resp = call_llm(msgs, max_tokens=20)
        rows.append([pos, resp.prompt_tokens, format_status("9443" in resp.text, "HIT", "MISS"), resp.text.strip()])
    print_section("Recall by Position")
    print_table(["Position", "in_tokens", "Target (9443)", "Reply"], rows, ["<", ">", "<", "<"])


if __name__ == "__main__":
    main()
