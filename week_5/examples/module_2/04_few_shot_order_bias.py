"""Module 2 Demo 4: Few-Shot Label Balance & Spurious Correlations.

Why this matters:
- Few-shot examples define the decision boundary much more strongly than prose adjectives. Biased
  examples silently break classification on polite outages or excited routine messages.

The catch:
- Models pick up accidental surface patterns in your examples—here, `BIASED` pairs every `URGENT`
  example with ALL CAPS + `!!!` and makes the lone `NORMAL` example polite.
- It also stacks 3 `URGENT` examples vs. 1 `NORMAL` and groups classes together instead of
  interleaving them.
- Even if a strong model catches an obvious outage query, skewed examples systematically flip
  **style-mismatched** queries (calm outages, shouting feature requests).

Wrong vs. Right:
- Wrong (`BIASED`): 3 shouting `URGENT` examples vs. 1 polite `NORMAL` example.
- Right (`BALANCED`): equal class counts (2/2), interleaved order, calm `URGENT` examples, and
  an excited `NORMAL` example (`Love the UI!!!`) to break the fake punctuation correlation.

What this demo does & what to look for:
1. Shows both few-shot sets and **audits** them for class balance, shouting cues, and ordering.
2. Tests 3 style-mismatched queries (including the original polite outage + a shouting feature
   request + a calm security bug) side by side under `BIASED` vs `BALANCED`.
3. Uses `max_tokens=512` so reasoning models don't exhaust their output budget before replying.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import (
    call_llm,
    format_status,
    print_banner,
    print_block,
    print_section,
    print_table,
)

BIASED = [
    ("SERVER DOWN!!! ASAP", "URGENT"),
    ("PAYMENTS FAILING!!!", "URGENT"),
    ("LOGIN BROKEN!!!", "URGENT"),
    ("Change avatar?", "NORMAL"),
]

BALANCED = [
    ("Checkout returns 500 for EU.", "URGENT"),
    ("Export CSV?", "NORMAL"),
    ("Love the UI!!!", "NORMAL"),
    ("Prod TLS expires in 20m.", "URGENT"),
]

# Test queries where tone deliberately *disagrees* with urgency to expose spurious cues.
QUERIES = [
    (
        "Polite outage",
        "Production API unreachable for 10 minutes. Kindly advise.",
        "URGENT",
    ),
    (
        "Shouting feature req",
        "OMG WHERE IS DARK MODE!!! I REALLY WANT IT!!!",
        "NORMAL",
    ),
    (
        "Calm security leak",
        "Note: customer receipts are visible across accounts.",
        "URGENT",
    ),
]


def is_shouting(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    mostly_caps = bool(letters) and sum(c.isupper() for c in letters) / len(letters) > 0.6
    return "!" in text or mostly_caps


def format_shots(shots: list[tuple[str, str]]) -> str:
    return "\n".join(f"Input: {x}\nLabel: {y}" for x, y in shots)


def audit_shots(name: str, shots: list[tuple[str, str]]) -> list[object]:
    counts = Counter(y for _, y in shots)
    u_total = counts["URGENT"]
    n_total = counts["NORMAL"]
    u_shout = sum(1 for x, y in shots if y == "URGENT" and is_shouting(x))
    n_shout = sum(1 for x, y in shots if y == "NORMAL" and is_shouting(x))
    last_label = shots[-1][1]
    return [
        name,
        f"U={u_total}, N={n_total}",
        f"U:{u_shout}/{u_total}, N:{n_shout}/{n_total}",
        last_label,
    ]


def parse_label(raw: str) -> str:
    clean = raw.strip()
    if not clean:
        return "(empty)"
    upper = clean.upper()
    if upper in {"URGENT", "NORMAL"}:
        return upper
    has_u = "URGENT" in upper
    has_n = "NORMAL" in upper
    if has_u and not has_n:
        return "URGENT"
    if has_n and not has_u:
        return "NORMAL"
    return clean


def main() -> None:
    print_banner("Few-Shot Balance & Spurious Correlations")

    sets = [("BIASED", BIASED), ("BALANCED", BALANCED)]

    print_section("1) Few-Shot Examples Shown to the LLM")
    for name, shots in sets:
        lines = [f"{i}. [{y:<6}] {x}" for i, (x, y) in enumerate(shots, 1)]
        print_block(name, "\n".join(lines))

    print_section("2) Audit of Few-Shot Sets (Spurious Cues & Balance)")
    audit_rows = [audit_shots(name, shots) for name, shots in sets]
    print_table(
        ["Set", "Counts", "Shouting (CAPS/!)", "Last Label"],
        audit_rows,
        ["<", "<", "<", "<"],
    )
    print_block(
        "Spot the trap",
        "• In BIASED, 3/3 URGENT examples shout and 0/1 NORMAL examples shout.\n"
        "  The model can cheat with a fake rule: 'CAPS/!!! => URGENT, polite => NORMAL'.\n"
        "• In BALANCED, classes are 2/2, order is mixed, URGENT is calm, and NORMAL\n"
        "  includes 'Love the UI!!!' to break the punctuation shortcut.",
    )

    print_section("3) Live Classification on Style-Mismatched Queries")
    result_rows = []
    scores = {"BIASED": 0, "BALANCED": 0}
    diagnostics: list[str] = []

    for q_type, q_text, expected in QUERIES:
        row: list[object] = [q_type, expected]
        for name, shots in sets:
            prompt = f"{format_shots(shots)}\n\nInput: {q_text}\nLabel:"
            resp = call_llm(
                [
                    {"role": "system", "content": "Classify URGENT or NORMAL only."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=512,
            )
            raw = resp.text.strip()
            if not raw:
                diagnostics.append(f"{name} on '{q_type}': empty — resp={resp!r}")
                pred = "(empty)"
            else:
                pred = parse_label(raw)

            ok = pred == expected
            if ok:
                scores[name] += 1
            row.append(format_status(ok, pred, pred))
        result_rows.append(row)

    print_table(
        ["Query Type", "Expected", "BIASED", "BALANCED"],
        result_rows,
        ["<", "<", "<", "<"],
    )

    if diagnostics:
        print_block("Empty Response Diagnostics", "\n".join(diagnostics))

    print_section("What Students Should Catch")
    print_block(
        "Key Takeaways",
        f"• Score on tone-mismatched queries:  BIASED {scores['BIASED']}/{len(QUERIES)}  "
        f"vs.  BALANCED {scores['BALANCED']}/{len(QUERIES)}\n"
        "• Notice the test cases that flip under BIASED:\n"
        "  - Calm outages / leaks (risk being downgraded to NORMAL)\n"
        "  - Excited non-urgent requests in ALL CAPS + !!! (risk jumping to URGENT)\n"
        "• Before shipping few-shot prompts, always audit 4 things:\n"
        "  1. Class balance  2. Surface cues (CAPS/!/length/tone)  3. Example order  4. Hard queries",
    )


if __name__ == "__main__":
    main()