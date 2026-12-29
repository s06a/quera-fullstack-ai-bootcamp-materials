"""Module 1 Demo 4: 'Lost in the Middle' positional recall test."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner

NEEDLE = "FACT: Project Falcon's failover port is 9443."


def main() -> None:
    print_banner("Positional Bias: Start vs. Middle vs. End")
    for pos in ("start", "middle", "end"):
        docs = [f"NOTE: cluster east-{i} disk=42% ok." for i in range(80)]
        idx = 0 if pos == "start" else (len(docs) // 2 if pos == "middle" else len(docs))
        docs.insert(idx, NEEDLE)
        msgs = [
            {"role": "system", "content": "Return the exact failover port number only."},
            {"role": "user", "content": "\n".join(docs) + "\n\nWhat is Project Falcon's failover port?"},
        ]
        mock_ans = "9443" if pos != "middle" else "Unable to confirm exact port."
        resp = call_llm(msgs, max_tokens=20, mock_fn=lambda m, _t, a=mock_ans: LLMResponse(a, estimate_messages_tokens(m), 0, 5, 22.0))
        print(f"pos={pos:<6} | in_tokens={resp.prompt_tokens:<4} | hit={'9443' in resp.text!s:<5} | reply={resp.text}")


if __name__ == "__main__":
    main()
