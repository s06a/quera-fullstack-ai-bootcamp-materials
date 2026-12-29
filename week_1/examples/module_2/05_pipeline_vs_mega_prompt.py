"""Module 2 Demo 5: Task decomposition pipeline beats a single mega-prompt."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

CONTRACT = "Sec 4: Vendor may raise renewal fees 25% with 15d notice. Sec 7: Liability cap 12m fees. Sec 9: Terminate 60d notice."


def main() -> None:
    print_banner("Decomposed 3-Stage Contract Review Pipeline")
    s1 = call_llm(
        [{"role": "system", "content": "Extract pricing, liability, termination clauses."}, {"role": "user", "content": CONTRACT}],
        max_tokens=80, mock_fn=lambda m, _t: LLMResponse("Renewal +25%/15d; Liability 12m; Term 60d.", estimate_messages_tokens(m), 0, 12, 12.0),
    )
    s2 = call_llm(
        [{"role": "system", "content": "Flag risks vs policy (max 10% raise, >=30d notice)."}, {"role": "user", "content": s1.text}],
        max_tokens=60, mock_fn=lambda m, _t: LLMResponse("HIGH RISK: +25% exceeds 10%; 15d under 30d.", estimate_messages_tokens(m), 0, 11, 12.0),
    )
    s3 = call_llm(
        [{"role": "system", "content": "Write 1-sentence exec summary."}, {"role": "user", "content": s2.text}],
        max_tokens=50, mock_fn=lambda m, _t: LLMResponse("Renegotiate Sec 4 before signing.", estimate_messages_tokens(m), 0, 7, 10.0),
    )
    print(f"Stage 1: {s1.text}\nStage 2: {s2.text}\nStage 3: {s3.text}")


if __name__ == "__main__":
    main()
