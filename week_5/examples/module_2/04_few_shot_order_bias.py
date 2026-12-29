"""Module 2 Demo 4: Few-shot balance and spurious keyword correlations."""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

BIASED = [("SERVER DOWN!!! ASAP", "URGENT"), ("PAYMENTS FAILING!!!", "URGENT"), ("LOGIN BROKEN!!!", "URGENT"), ("Change avatar?", "NORMAL")]
BALANCED = [("Checkout returns 500 for EU.", "URGENT"), ("Export CSV?", "NORMAL"), ("Love the UI!!!", "NORMAL"), ("Prod TLS expires in 20m.", "URGENT")]
QUERY = "Production API unreachable for 10 minutes. Kindly advise."


def main() -> None:
    print_banner("Few-Shot Balance & Spurious Correlations")
    for name, shots, mock_lbl in [("BIASED", BIASED, "NORMAL"), ("BALANCED", BALANCED, "URGENT")]:
        txt = "\n".join(f"Input: {x}\nLabel: {y}" for x, y in shots)
        resp = call_llm(
            [{"role": "system", "content": "Classify URGENT or NORMAL only."}, {"role": "user", "content": f"{txt}\n\nInput: {QUERY}\nLabel:"}],
            max_tokens=10, mock_fn=lambda m, _t, lbl=mock_lbl: LLMResponse(lbl, estimate_messages_tokens(m), 0, 2, 12.0),
        )
        print(f"{name:<8} | counts={dict(Counter(y for _, y in shots))} | output={resp.text}")


if __name__ == "__main__":
    main()
