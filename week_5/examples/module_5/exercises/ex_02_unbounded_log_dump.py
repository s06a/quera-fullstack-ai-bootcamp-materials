"""Exercise 5.2: Compact Oversized Build/Runtime Logs.

Why this matters:
- Dumping hundreds of raw `DEBUG` lines into an agent trace inflates costs and drowns out the
  exact exception line across every subsequent turn.

The catch:
- Simply keeping `head` + `tail` can miss an `Exception:` buried in the middle, while deleting the
  middle silently removes recoverability. Extract key error highlights from the middle AND include
  an omission marker referencing `log_id` (`log_55`).

Wrong (current bug) vs. Right (expected fix):
- Wrong: returning all 183 raw lines verbatim.
- Right: when lines exceed `max_lines`, keep head, an omission marker containing `log_id`, middle
  error lines (`Error:`, `Exception:`, `FAIL `), and tail—keeping total output <= 32 lines.

What you should understand & how to verify:
- Filter noisy tool output inside the tool wrapper while keeping errors and an artifact pointer.
- Run this script: assertions check <= 32 lines plus presence of `Redis refused` and `log_55`.
"""
from __future__ import annotations


def wrap_log_output(log_text: str, log_id: str, max_lines: int = 30) -> str:
    # BUG: dumps all lines verbatim into context!
    return log_text


def main() -> None:
    raw = "\n".join(["Start"] + [f"DEBUG line {i}" for i in range(180)] + ["Exception: Redis refused", "Failed"])
    out = wrap_log_output(raw, "log_55", max_lines=30)
    assert len(out.splitlines()) <= 32, f"FAIL: {len(out.splitlines())} lines (expected <= 32)."
    assert "Redis refused" in out and "log_55" in out, "FAIL: missing error line or log_id pointer!"
    print(
        f"\n  ✓ PASS  Exercise 5.2: Compacted Build Log\n"
        f"  {'─' * 52}\n"
        f"    lines       : 183 -> {len(out.splitlines())} (limit <= 32)\n"
        f"    error_line  : preserved\n"
        f"    log_id      : log_55"
    )


if __name__ == "__main__":
    main()
