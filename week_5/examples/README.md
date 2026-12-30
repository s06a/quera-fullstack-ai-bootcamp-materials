# Week 5: Applied Context Engineering — Live Examples & Student Exercises

Runnable Python demos and troubleshooting exercises for **Modules 1–6**. Scripts use Python stdlib plus `python-dotenv` (to auto-load `.env`), with optional `tiktoken` for exact token counts, and work with any **OpenAI-compatible Chat Completions API**.

## Setup

### 1. Install Dependencies

From the **repository root** (recommended inside a virtual environment):

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If you are currently inside `week_5/examples/`, run:

```bash
pip install -r ../../requirements.txt
```

`requirements.txt` installs:
- `python-dotenv` — auto-loads `.env` in `llm_client.py`
- `tiktoken` — exact OpenAI `cl100k_base` token counts in `count_tokens_approx()`
- `urllib3<2` (Python < 3.10 only) — avoids the `NotOpenSSLWarning` on macOS system Python 3.9

### 2. Configure Environment Variables

`llm_client.py` automatically loads `.env` from either `week_5/examples/.env` or the repository root `.env`. Existing shell environment variables take precedence over `.env`.

```bash
cp .env.example .env   # run from the repository root
```

| Variable | Required | Default (if unset) | Description |
| --- | --- | --- | --- |
| `OPENAI_API_KEY` | Yes (for live mode) | None (falls back to mock) | API key for your OpenAI-compatible provider |
| `OPENAI_BASE_URL` | No | `https://api.avalai.ir/v1` | Base URL ending in `/v1` |
| `LLM_MODEL` | No | `deepseek-v4.1-flash` | Model name supported by `OPENAI_BASE_URL` |

**Provider examples (put in `.env` or `export` in your shell):**

OpenAI:

```env
OPENAI_API_KEY=your-openai-key
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

Local Ollama:

```env
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
```

OpenRouter:

```env
OPENAI_API_KEY=your-openrouter-key
OPENAI_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=openai/gpt-4o-mini
```

Without `OPENAI_API_KEY` (or when passing `--mock`), scripts fall back to a clearly labeled deterministic mock responder.

## Verify Your Configuration

Run from the repository root:

```bash
python3 -c "
import os, sys
sys.path.insert(0, 'week_5/examples')
import llm_client as c
k = os.getenv('OPENAI_API_KEY')
print('is_live_mode :', c.is_live_mode())
print('API key set  :', bool(k), f'(len={len(k)})' if k else '')
print('BASE_URL     :', os.getenv('OPENAI_BASE_URL') or c.DEFAULT_BASE_URL)
print('LLM_MODEL    :', os.getenv('LLM_MODEL') or c.DEFAULT_MODEL)
print('Live test    :', c.call_llm([{'role': 'user', 'content': 'Reply with exactly: OK'}], max_tokens=10))
"
```

## Running Examples & Exercises

Run all commands from the repository root (scripts work from any working directory):

```bash
# Live demo (banner should show [LIVE LLM])
python3 week_5/examples/module_1/01_prompt_vs_context.py

# Force mock mode (no API call)
python3 week_5/examples/module_1/03_prefix_kv_cache_order.py --mock

# Student exercise (fails with AssertionError until you fix the # BUG: comment)
python3 week_5/examples/module_1/exercises/ex_01_broken_prefix_cache.py
```

## Module Index

| Module | Topic | Examples | Exercises |
| --- | --- | --- | --- |
| `module_1` | Context Anatomy, Attention Physics & Token Economics | 6 scripts | 5 bugs |
| `module_2` | Prompt Engineering as Software Architecture | 6 scripts | 5 bugs |
| `module_3` | Retrieval, Grounding & Dynamic Context Assembly | 6 scripts | 5 bugs |
| `module_4` | Context Lifecycle, Memory Systems & Compaction | 6 scripts | 5 bugs |
| `module_5` | Tool Schemas, State Machines & Agentic Context | 6 scripts | 5 bugs |
| `module_6` | Caching, Latency, Security, Evals & Capstone | 6 scripts | 5 bugs |

## Common Issues

- **Shows `[MOCK FALLBACK]` even with `.env`:** Check that `.env` is in the repository root or `week_5/examples/` (not a subfolder), has no typos in `OPENAI_API_KEY`, and `--mock` isn't passed.
- **HTTP 401 / 403 / 404 errors:** Ensure `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `LLM_MODEL` match the same provider. Because defaults target AvalAI (`https://api.avalai.ir/v1`, `deepseek-v4.1-flash`), always set both `OPENAI_BASE_URL` and `LLM_MODEL` when using another provider.
- **`ModuleNotFoundError: No module named 'dotenv'`:** Run `pip install -r requirements.txt` using the same Python interpreter you invoke for the scripts (`python3 -m pip install -r requirements.txt`).
- **`NotOpenSSLWarning` on macOS Python 3.9:** `pip install -r requirements.txt` pins `urllib3<2` on Python < 3.10 to suppress this warning. Using Python 3.10+ also resolves it.
