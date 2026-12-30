"""Shared OpenAI-compatible live LLM client and token utilities for Week 5 examples.

What this module provides:
- Reads `OPENAI_BASE_URL`, `LLM_MODEL`, and `OPENAI_API_KEY` exclusively from `.env`
  at the repository root (no defaults, no shell env fallback, no subfolder `.env`).
- `call_llm()`: sends requests to any OpenAI-compatible `/chat/completions` endpoint
  (no mock fallback; raises RuntimeError if `.env` or any required key is missing).
- Helper utilities used across Modules 1-6: `count_tokens_approx()`,
  `estimate_messages_tokens()`, `shared_prefix_chars()`, `estimate_request_cost()`,
  and `strip_json_fences()`.
"""
from __future__ import annotations

import json, os, re, shutil, sys, textwrap, time, urllib.error, urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

ROOT_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
_MD_FENCE = "`" * 3
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_ANSI_RESET = "\033[0m"
_ANSI_BOLD = "\033[1m"
_ANSI_DIM = "\033[2m"
_ANSI_CYAN = "\033[36m"
_ANSI_GREEN = "\033[32m"
_ANSI_YELLOW = "\033[33m"
_ANSI_RED = "\033[31m"


def _load_config() -> tuple[str, str, str]:
    if not ROOT_ENV_PATH.is_file():
        raise RuntimeError(
            f"Root .env file not found at {ROOT_ENV_PATH}. "
            "Copy .env.example to .env at the repository root and set "
            "OPENAI_BASE_URL, LLM_MODEL, and OPENAI_API_KEY."
        )
    config = dotenv_values(ROOT_ENV_PATH)
    base_url = (config.get("OPENAI_BASE_URL") or "").strip().rstrip("/")
    model = (config.get("LLM_MODEL") or "").strip()
    api_key = (config.get("OPENAI_API_KEY") or "").strip()
    missing = [
        name
        for name, value in (
            ("OPENAI_BASE_URL", base_url),
            ("LLM_MODEL", model),
            ("OPENAI_API_KEY", api_key),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(
            f"Missing {', '.join(missing)} in {ROOT_ENV_PATH}."
        )
    return base_url, model, api_key


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int = 0
    cached_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: float = 0.0
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    model: str = ""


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
) -> LLMResponse:
    """Call an OpenAI-compatible /chat/completions endpoint using root .env config."""
    base_url, model, api_key = _load_config()
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if tools:
        payload["tools"] = tools
    if tool_choice is not None:
        payload["tool_choice"] = tool_choice
    if response_format is not None:
        payload["response_format"] = response_format

    req = urllib.request.Request(
        url=f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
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
        model=body.get("model", model),
    )


def _use_color() -> bool:
    return sys.stdout.isatty() and not os.getenv("NO_COLOR")


def _style(text: str, *codes: str) -> str:
    if not _use_color() or not codes:
        return text
    return "".join(codes) + text + _ANSI_RESET


def _term_width(max_width: int = 88) -> int:
    return max(60, min(max_width, shutil.get_terminal_size(fallback=(max_width, 24)).columns))


def _visible_len(text: str) -> int:
    return len(_ANSI_RE.sub("", text))


def _pad(text: str, align: str, width: int) -> str:
    gap = max(0, width - _visible_len(text))
    if align == ">":
        return " " * gap + text
    if align == "^":
        left = gap // 2
        return " " * left + text + " " * (gap - left)
    return text + " " * gap


def _wrap_lines(text: str, width: int) -> list[str]:
    out: list[str] = []
    for para in text.splitlines() or [""]:
        if not para.strip():
            out.append("")
        else:
            out.extend(
                textwrap.wrap(para, width=width, replace_whitespace=False, drop_whitespace=True) or [""]
            )
    return out


def print_banner(title: str) -> None:
    _, model, _ = _load_config()
    width = _term_width()
    line = f" {title}  [{model}] "
    inner = max(len(line), min(width - 2, max(len(line), 56)))
    print()
    print(_style("╭" + "─" * inner + "╮", _ANSI_CYAN))
    print(_style("│", _ANSI_CYAN) + _style(line.ljust(inner), _ANSI_BOLD) + _style("│", _ANSI_CYAN))
    print(_style("╰" + "─" * inner + "╯", _ANSI_CYAN))


def print_section(title: str) -> None:
    width = _term_width()
    prefix = f"── {title} "
    rule = "─" * max(4, width - len(prefix))
    print(f"\n{_style(prefix + rule, _ANSI_CYAN, _ANSI_BOLD)}")


def print_kv(label: str, value: Any, width: int = 16) -> None:
    print(f"  {_style(f'{label:<{width}}', _ANSI_DIM)} : {value}")


def print_block(label: str, text: str, *, color: str = "") -> None:
    width = _term_width() - 4
    codes = (_ANSI_BOLD, color) if color else (_ANSI_BOLD,)
    print(_style(f"  {label}", *codes))
    bar = _style("│", _ANSI_DIM)
    for line in _wrap_lines(str(text).strip(), width):
        print(f"  {bar} {line}")


def print_json(label: str, data: Any) -> None:
    print_block(label, json.dumps(data, indent=2, ensure_ascii=False))


def print_table(headers: list[str], rows: list[list[Any]], alignments: list[str] | None = None) -> None:
    str_rows = [[str(cell) for cell in row] for row in rows]
    aligns = alignments or ["<"] * len(headers)
    widths = [
        max(_visible_len(headers[i]), *(_visible_len(r[i]) for r in str_rows)) if str_rows else _visible_len(headers[i])
        for i in range(len(headers))
    ]

    def _fmt(cells: list[str], *, bold: bool = False) -> str:
        parts = [
            _style(_pad(cell, aligns[i], widths[i]), _ANSI_BOLD) if bold else _pad(cell, aligns[i], widths[i])
            for i, cell in enumerate(cells)
        ]
        return "  │ " + " │ ".join(parts) + " │"

    print(_style("  ┌─" + "─┬─".join("─" * w for w in widths) + "─┐", _ANSI_DIM))
    print(_fmt(headers, bold=True))
    print(_style("  ├─" + "─┼─".join("─" * w for w in widths) + "─┤", _ANSI_DIM))
    for row in str_rows:
        print(_fmt(row))
    print(_style("  └─" + "─┴─".join("─" * w for w in widths) + "─┘", _ANSI_DIM))


def format_status(ok: bool, true_label: str = "PASS", false_label: str = "FAIL") -> str:
    if ok:
        return _style(f"✓ {true_label}", _ANSI_GREEN, _ANSI_BOLD)
    return _style(f"✗ {false_label}", _ANSI_RED, _ANSI_BOLD)
