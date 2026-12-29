"""Exercise 5.2: Compact logs > max_lines while keeping head, error lines, tail, and log_id."""
from __future__ import annotations


def wrap_log_output(log_text: str, log_id: str, max_lines: int = 30) -> str:
    # BUG: dumps all lines verbatim into context!
    return log_text


def main() -> None:
    raw = "\n".join(["Start"] + [f"DEBUG line {i}" for i in range(180)] + ["Exception: Redis refused", "Failed"])
    out = wrap_log_output(raw, "log_55", max_lines=30)
    assert len(out.splitlines()) <= 32, f"FAIL: {len(out.splitlines())} lines (expected <= 32)."
    assert "Redis refused" in out and "log_55" in out, "FAIL: missing error line or log_id pointer!"
    print(f"PASS: compacted 183 lines -> {len(out.splitlines())} lines.")


if __name__ == "__main__":
    main()
