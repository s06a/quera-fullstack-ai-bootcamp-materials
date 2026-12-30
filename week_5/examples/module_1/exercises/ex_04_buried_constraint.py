"""Exercise 1.4: Rescue a Buried Critical Rule & Trim Low-Signal Logs.

Why this matters:
- In incident-response and coding agents, burying a critical safety rule inside repetitive `INFO`
  logs risks both positional recall failure and instruction dilution (context rot).

The catch:
- Do not naively slice `logs[-5:]` or `logs[:5]`—filtering blindly can accidentally drop the rare
  `ERROR` line you actually need to diagnose the issue!

Wrong (current bug) vs. Right (expected fix):
- Wrong: inserting `rule` at `len(logs) // 2` surrounded by all 40 repetitive `INFO` heartbeats.
- Right: placing `rule` at a window edge (start or end), keeping all non-`INFO` lines (like
  `ERROR`), and capping `INFO` lines to at most `max_noise_lines` (default 5).

What you should understand & how to verify:
- Protect critical rules with both edge placement and aggressive noise filtering.
- Run this script: assertions check edge placement, `INFO` count <= 5, and preservation of the
  `ERROR disk 94%` line.
"""
from __future__ import annotations


def assemble_context(rule: str, logs: list[str], question: str, max_noise_lines: int = 5) -> str:
    # BUG: buries rule in the middle of all noisy INFO logs!
    mid = len(logs) // 2
    return "\n".join([*logs[:mid], rule, *logs[mid:]]) + f"\n\nQuestion: {question}"


def main() -> None:
    rule = "CRITICAL RULE: Never restart prod-db-1 without SRE approval."
    logs = [f"INFO heartbeat ok node-{i}" for i in range(40)] + ["ERROR disk 94% on prod-db-1"]
    lines = assemble_context(rule, logs, "Next step?").splitlines()
    assert lines[0] == rule or lines[-3] == rule or lines[-1] == rule, "FAIL: rule is buried in the middle!"
    noise = sum(1 for ln in lines if ln.startswith("INFO "))
    assert noise <= 5, f"FAIL: kept {noise} INFO lines (expected <= 5)."
    assert any("ERROR disk 94%" in ln for ln in lines), "FAIL: dropped ERROR line!"
    print(
        f"\n  ✓ PASS  Exercise 1.4: Edge-Placed Rule & Log Trimming\n"
        f"  {'─' * 52}\n"
        f"    rule_position : window edge\n"
        f"    info_lines    : {noise} (limit <= 5)\n"
        f"    error_line    : preserved"
    )


if __name__ == "__main__":
    main()
