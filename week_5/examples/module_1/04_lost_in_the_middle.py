"""Module 1 Demo 4: Positional Bias & 'Lost in the Middle'.

Why this matters:
- Where a fact sits inside the prompt changes how strongly the model attends to it, even when the
  exact same tokens are present.

The catch:
- Advertised context length (e.g., 128k-200k tokens) is NOT a flat reliability guarantee. Recall
  typically follows a U-shaped curve (strong at start and end, weaker in the middle).
- Why the tiny original demo stayed green: 80 unrelated lines (~1k tokens) let a distinct needle
  stand out. Real failures happen when the needle is buried among hundreds/thousands of
  similarly formatted, near-miss records.

Wrong vs. Right:
- Wrong: dumping critical rules or top-ranked evidence into the middle of long background logs.
- Right: placing immutable rules and highest-signal evidence near the edges (start/end), and
  dropping low-signal noise altogether.

What this demo does & what to look for:
- Places the exact same `NEEDLE` (`Project Falcon` -> `9443`) at 5 positions (0%, 25%, 50%, 75%,
  100%) inside the exact same haystack of lookalike registry records (identical `in_tokens`).
- Watch for `MISS` (often returning a nearby lookalike's port) in the middle positions while
  `start` and `end` stay `HIT`.
- Tune difficulty without editing code: `N_DOCS=1000 python <this_file>.py`
"""
from __future__ import annotations

import os
import random
import sys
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

TARGET_SERVICE = "Project Falcon"
TARGET_PORT = "9443"
TARGET_RECORD_ID = 4821

NEEDLE = (
    f"RECORD #{TARGET_RECORD_ID} | service={TARGET_SERVICE} | region=us-east-1 "
    f"| role=failover | port={TARGET_PORT} | status=active | owner=platform-core"
)

LOOKALIKE_SERVICES = [
    "Project Falco",
    "Project Falconet",
    "Project Falconry",
    "Project Falconer",
    "Project Fallow",
    "Project Falsetto",
    "Project Halcon",
    "Project Vulcan",
    "Project Talon",
    "Project Alcon",
    "Project Balcon",
    "Project Beacon",
    "Project FalconLabs",
    "Project FalconPay",
    "Project FalconMail",
    "Project FalconAuth",
    "Project FalconSync",
    "Project FalconGrid",
    "Project FalconMesh",
    "Project FalconCore",
    "Project FalconEdge",
    "Project FalconVault",
]

OTHER_PREFIXES = [
    "Atlas", "Boreal", "Cinder", "Drift", "Ember", "Forge", "Grove", "Harbor",
    "Ion", "Juniper", "Kestrel", "Lumen", "Monolith", "Nimbus", "Opal", "Prism",
    "Quartz", "Ridge", "Sable", "Timber", "Umber", "Vector", "Willow", "Zenith",
]

REGIONS = ["us-east-1", "us-west-2", "eu-central-1", "eu-west-1", "ap-south-1"]
OWNERS = ["platform-core", "edge-infra", "data-ops", "payments-sre", "identity-team"]

POSITIONS = [
    ("start (0%)", 0.0),
    ("early-mid (25%)", 0.25),
    ("middle (50%)", 0.50),
    ("late-mid (75%)", 0.75),
    ("end (100%)", 1.0),
]


def build_distractors(n_docs: int, seed: int = 42) -> list[str]:
    rng = random.Random(seed)
    ids = [i for i in range(1000, 9999) if i != TARGET_RECORD_ID]
    rng.shuffle(ids)

    close_ports = [p for p in range(9400, 9499) if str(p) != TARGET_PORT]
    all_ports = [p for p in range(9000, 9999) if str(p) != TARGET_PORT]

    docs: list[str] = []
    for i in range(n_docs):
        # Mix ~25% lexically similar services throughout the haystack.
        if i % 4 == 0:
            service = f"{LOOKALIKE_SERVICES[i % len(LOOKALIKE_SERVICES)]}-{i:03d}"
            port = rng.choice(close_ports)
        else:
            prefix = rng.choice(OTHER_PREFIXES)
            service = f"Project {prefix}-{i:03d}"
            port = rng.choice(all_ports)

        rec_id = ids[i % len(ids)]
        region = rng.choice(REGIONS)
        owner = rng.choice(OWNERS)
        docs.append(
            f"RECORD #{rec_id} | service={service} | region={region} "
            f"| role=failover | port={port} | status=active | owner={owner}"
        )

    rng.shuffle(docs)
    return docs


def main() -> None:
    n_docs = max(20, int(os.getenv("N_DOCS", "500")))
    print_banner(f"Positional Bias: Start vs. Middle vs. End ({n_docs} distractor records)")

    base_docs = build_distractors(n_docs)
    rows = []
    curve_lines = []
    hits = 0

    for label, frac in POSITIONS:
        docs = list(base_docs)
        idx = min(int(round(frac * len(docs))), len(docs))
        docs.insert(idx, NEEDLE)

        msgs = [
            {
                "role": "system",
                "content": (
                    "You are reading a service registry. Return ONLY the exact failover port "
                    "number for the exact service name asked (no prefix, no explanation). "
                    "Do not confuse it with similarly named services."
                ),
            },
            {
                "role": "user",
                "content": (
                    "\n".join(docs)
                    + f"\n\nWhat is the exact failover port for '{TARGET_SERVICE}'?"
                ),
            },
        ]

        resp = call_llm(msgs, max_tokens=30)
        reply = resp.text.strip().replace("\n", " ")
        is_hit = TARGET_PORT in reply
        if is_hit:
            hits += 1

        bar = "█ HIT" if is_hit else f"░ MISS (got {reply!r})"
        curve_lines.append(f"{label:<16}: {bar}")
        rows.append(
            [
                label,
                f"{idx}/{len(docs) - 1}",
                resp.prompt_tokens,
                format_status(is_hit, "HIT", "MISS"),
                reply,
            ]
        )

    print_section("Recall by Position")
    print_table(
        ["Position", "idx/total", "in_tokens", f"Target ({TARGET_PORT})", "Reply"],
        rows,
        ["<", ">", ">", "<", "<"],
    )

    print_section("Recall Curve")
    print_block("U-Curve Check", "\n".join(curve_lines))

    if hits == len(POSITIONS):
        print_block(
            "Note",
            f"All {hits}/{len(POSITIONS)} positions HIT at N_DOCS={n_docs}.\n"
            f"Stronger/long-context models resist noise longer—rerun with a bigger haystack:\n"
            f"  N_DOCS={n_docs * 2} python {Path(__file__).name}\n"
            f"  N_DOCS={n_docs * 3} python {Path(__file__).name}",
        )
    elif hits == 0:
        print_block(
            "Note",
            f"All 0/{len(POSITIONS)} positions missed at N_DOCS={n_docs}. "
            f"Try lowering N_DOCS (e.g. N_DOCS={max(100, n_docs // 2)}).",
        )


if __name__ == "__main__":
    main()