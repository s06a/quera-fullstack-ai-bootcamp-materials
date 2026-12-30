"""Minimal zero-dependency OpenAI-compatible LLM client for Week 1 examples."""
from __future__ import annotations

import json, os, re, sys, time, urllib.error, urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

DEFAULT_BASE_URL = "https://api.avalai.ir/v1"
DEFAULT_MODEL = "deepseek-v4.1-flash"
OPENAI_API_KEY="aa-hmajzxw5bb1tVFgQHJZtXx6cU96lHgE2PYZG0fVkSGQxdsbO"
_MD_FENCE = "`" * 3


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int = 0
    cached_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: float = 0.0
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    used_mock: bool = False
    model: str = DEFAULT_MODEL


def is_live_mode() -> bool:
    return "--mock" not in sys.argv and bool(os.getenv("OPENAI_API_KEY"))


def count_tokens_approx(text: str) -> int:
    """Use tiktoken if installed; otherwise use a script/punctuation-aware heuristic."""
    try:
        import tiktoken  # type: ignore
        return len(tiktoken.get_encoding("cl100k_base").encode(text))
    except Exception:
        if not text:
            return 0
        ascii_text = "".join(ch if ord(ch) < 128 else "" for ch in text)
        non_ascii = len(text) - len(ascii_text)
        est = 0.0
        for ch in re.findall(r"[A-Za-z]+|\d+|[^\sA-Za-z\d]|\s+", ascii_text):
            if ch.isspace():
                est += max(1, len(ch) // 4) if len(ch) > 1 else 0.25
            elif ch.isdigit():
                est += max(1, (len(ch) + 2) // 3)
            elif len(ch) == 1:
                est += 1.0
            else:
                est += max(1.0, len(ch) / 4.2)
        return int(round(est + non_ascii * 1.15))


def estimate_messages_tokens(messages: list[dict[str, Any]]) -> int:
    total = sum(4 + count_tokens_approx(str(m.get("content", ""))) for m in messages)
    total += sum(count_tokens_approx(json.dumps(m["tool_calls"])) for m in messages if m.get("tool_calls"))
    return total + 2


def shared_prefix_chars(a: str, b: str) -> int:
    i, n = 0, min(len(a), len(b))
    while i < n and a[i] == b[i]:
        i += 1
    return i


def estimate_request_cost(
    uncached_input: int, cached_input: int, output_tokens: int,
    price_in_per_m: float = 3.00, price_cached_per_m: float = 0.30, price_out_per_m: float = 15.00,
) -> float:
    return (
        (uncached_input / 1_000_000) * price_in_per_m
        + (cached_input / 1_000_000) * price_cached_per_m
        + (output_tokens / 1_000_000) * price_out_per_m
    )


def strip_json_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith(_MD_FENCE):
        text = re.sub(rf"^{_MD_FENCE}[a-zA-Z0-9_-]*\s*", "", text)
        text = re.sub(rf"\s*{_MD_FENCE}$", "", text)
    return text.strip()


def call_llm(
    messages: list[dict[str, Any]], *,
    tools: list[dict[str, Any]] | None = None,
    tool_choice: str | dict[str, Any] | None = None,
    response_format: dict[str, Any] | None = None,
    temperature: float = 0.0,
    max_tokens: int = 400,
    mock_fn: Callable[[list[dict[str, Any]], list[dict[str, Any]] | None], LLMResponse] | None = None,
) -> LLMResponse:
    """Call an OpenAI-compatible /chat/completions endpoint or fall back to mock_fn."""
    model = os.getenv("LLM_MODEL") or DEFAULT_MODEL
    if not is_live_mode():
        if mock_fn is not None:
            resp = mock_fn(messages, tools)
            resp.used_mock = True
            resp.model = f"mock({model})"
            return resp
        p_toks = estimate_messages_tokens(messages) + (count_tokens_approx(json.dumps(tools)) if tools else 0)
        return LLMResponse("[MOCK] Set OPENAI_API_KEY for live mode.", p_toks, 0, 10, 15.0, used_mock=True, model=f"mock({model})")

    base_url = (os.getenv("OPENAI_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    payload: dict[str, Any] = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    if tools:
        payload["tools"] = tools
    if tool_choice is not None:
        payload["tool_choice"] = tool_choice
    if response_format is not None:
        payload["response_format"] = response_format

    req = urllib.request.Request(
        url=f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}", "Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"LLM API HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')}") from exc
    choice = body["choices"][0]["message"]
    usage = body.get("usage", {})
    return LLMResponse(
        text=choice.get("content") or "",
        prompt_tokens=int(usage.get("prompt_tokens", estimate_messages_tokens(messages))),
        cached_tokens=int((usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)),
        completion_tokens=int(usage.get("completion_tokens", 0)),
        latency_ms=(time.perf_counter() - t0) * 1000.0,
        tool_calls=choice.get("tool_calls") or [],
        used_mock=False,
        model=body.get("model", model),
    )


def print_banner(title: str) -> None:
    mode = "LIVE LLM" if is_live_mode() else "MOCK FALLBACK (set OPENAI_API_KEY for live)"
    print(f"\n=== {title} [{mode}] ===")
