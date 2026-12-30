"""Module 1 Demo 2: Stateless API Calls & Super-Linear Token Billing.

Why this matters:
- Unbounded conversation replay is the fastest way to blow up token budgets and hit context rot
  in multi-turn chat and agent apps.

The catch:
- Many developers assume follow-up turns only bill for the new user sentence. They do not: LLM
  APIs are stateless function calls. "Chat memory" is just your app re-sending the entire history
  on every request, so cumulative input tokens grow faster than linearly (quadratically over long
  sessions) unless truncated, compacted, or cached.

Wrong vs. Right:
- Wrong: treating the API as stateful and appending messages to `history` forever.
- Right: tracking new tokens vs. per-turn input (`turn_in`), turn-over-turn growth (`added_tok`),
  and cumulative input (`cum_in`), then budgeting/compacting history (see Module 4).

What this demo does & what to look for:
- Runs 3 short follow-up turns, re-sending all prior messages each time.
- Compare `new_tok` (just the new question) against `turn_in` (actual billed prompt tokens) and
  `added_tok` (extra tokens added from replaying the previous Q&A).
- Watch `cum_in` and `billed/new` climb even for 1-sentence questions and replies.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import (
    call_llm,
    count_tokens_approx,
    print_banner,
    print_block,
    print_section,
    print_table,
)

TURNS = ["What is a Python dataclass?", "Give one benefit over a dict.", "Show a 1-line example."]


def main() -> None:
    print_banner("Stateless Function Call & Cumulative Tokens")
    history = [{"role": "system", "content": "You are a concise Python tutor (1 sentence max)."}]
    total_in = 0
    cum_new = 0
    prev_in: int | None = None
    rows = []

    for turn, user_msg in enumerate(TURNS, 1):
        history.append({"role": "user", "content": user_msg})
        sent_msgs = len(history)
        new_tok = count_tokens_approx(user_msg)
        cum_new += new_tok

        resp = call_llm(history, max_tokens=60)
        reply_tok = (
            getattr(resp, "completion_tokens", None)
            or getattr(resp, "output_tokens", None)
            or count_tokens_approx(resp.text)
        )
        history.append({"role": "assistant", "content": resp.text})

        turn_in = resp.prompt_tokens
        total_in += turn_in
        added_tok = "—" if prev_in is None else f"+{turn_in - prev_in}"
        billed_ratio = f"{total_in / cum_new:.1f}x" if cum_new else "—"
        prev_in = turn_in

        rows.append([turn, sent_msgs, f"~{new_tok}", turn_in, added_tok, total_in, billed_ratio])

        print_section(f"Turn {turn}: {user_msg} (new ~{new_tok} tok)")
        print_block(f"Reply (~{reply_tok} tok)", resp.text)

    print_section("Cumulative Input Token Growth")
    print_table(
        ["Turn", "Msgs", "new_tok", "turn_in", "added_tok", "cum_in", "billed/new"],
        rows,
        [">", ">", ">", ">", ">", ">", ">"],
    )

    first_in = rows[0][3]
    last_in = rows[-1][3]
    growth_pct = ((last_in - first_in) / first_in * 100) if first_in else 0.0
    total_ratio = f"{total_in / cum_new:.1f}x" if cum_new else "—"
    print_block(
        "Takeaway",
        f"• New user text sent across {len(TURNS)} turns: ~{cum_new} tokens\n"
        f"• Actual input tokens billed (cumulative):  {total_in} tokens ({total_ratio} the new text)\n"
        f"• Per-turn input grew from {first_in} → {last_in} tokens (+{last_in - first_in}, +{growth_pct:.0f}%)\n"
        f"• Each turn re-sends & re-bills all prior Q&A because the API has no server-side memory.",
    )


if __name__ == "__main__":
    main()