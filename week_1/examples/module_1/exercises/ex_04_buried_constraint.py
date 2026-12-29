"""Exercise 1.4: Place critical rule at an edge (start/end) and trim noisy INFO lines to <= 5."""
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
    print(f"PASS: edge-placed rule, noise trimmed to {noise} INFO lines.")


if __name__ == "__main__":
    main()
