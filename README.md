# Week 5: Applied Context Engineering

Slides, runnable Python demos, and hands-on debugging exercises for **Applied Context Engineering (Modules 1–6)**.

All demos work with any **OpenAI-compatible Chat Completions API** (OpenAI, AvalAI, OpenRouter, Ollama, vLLM, etc.) and also support a deterministic `--mock` fallback when no API key is configured.

## Course Contents

| Module | Topic | Slides | Demos | Exercises |
| --- | --- | --- | --- | --- |
| 1 | Context Anatomy, Attention Physics & Token Economics | [module_1.md](week_5/slides/module_1.md) | [module_1/](week_5/examples/module_1/) (6) | [exercises/](week_5/examples/module_1/exercises/) (5) |
| 2 | Prompt Engineering as Software Architecture | [module_2.md](week_5/slides/module_2.md) | [module_2/](week_5/examples/module_2/) (6) | [exercises/](week_5/examples/module_2/exercises/) (5) |
| 3 | Retrieval, Grounding & Dynamic Context Assembly | [module_3.md](week_5/slides/module_3.md) | [module_3/](week_5/examples/module_3/) (6) | [exercises/](week_5/examples/module_3/exercises/) (5) |
| 4 | Context Lifecycle, Memory Systems & Compaction | [module_4.md](week_5/slides/module_4.md) | [module_4/](week_5/examples/module_4/) (6) | [exercises/](week_5/examples/module_4/exercises/) (5) |
| 5 | Tool Schemas, State Machines & Agentic Context | [module_5.md](week_5/slides/module_5.md) | [module_5/](week_5/examples/module_5/) (6) | [exercises/](week_5/examples/module_5/exercises/) (5) |
| 6 | Caching, Latency, Security, Evals & Capstone | [module_6.md](week_5/slides/module_6.md) | [module_6/](week_5/examples/module_6/) (6) | [exercises/](week_5/examples/module_6/exercises/) (5) |

## Repository Structure

```text
.
├── .env.example                 # Template for API key, base URL, and model
├── requirements.txt             # Python dependencies
├── README.md                    # This guide
└── week_5/
    ├── slides/                  # Marp slide decks (module_1.md – module_6.md)
    └── examples/
        ├── README.md            # Detailed guide for running demos & exercises
        ├── llm_client.py        # Shared OpenAI-compatible client + .env loader
        └── module_1/ – module_6/
            ├── 01_*.py – 06_*.py
            └── exercises/
                └── ex_01_*.py – ex_05_*.py
```

## Quick Start

### 1. Prerequisites

- **Python 3.10+** recommended (Python 3.9 also works; `requirements.txt` pins `urllib3<2` on Python < 3.10 to silence the LibreSSL warning on macOS).
- An API key for any OpenAI-compatible endpoint (optional—you can run demos in `--mock` mode without one).

### 2. Create a Virtual Environment & Install Dependencies

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` in the repository root and fill in your credentials:

```bash
cp .env.example .env
```

```env
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://api.avalai.ir/v1
LLM_MODEL=deepseek-v4.1-flash
```

`week_5/examples/llm_client.py` automatically loads `.env` from `week_5/examples/.env` or the repository root (shell environment variables still take precedence if already exported).

> **Note:** If you use a different provider (OpenAI, OpenRouter, Ollama, vLLM), make sure both `OPENAI_BASE_URL` and `LLM_MODEL` match that provider. See [week_5/examples/README.md](week_5/examples/README.md) for examples.

### 4. Verify LLM Connectivity

```bash
python3 -c "
import sys
sys.path.insert(0, 'week_5/examples')
from llm_client import call_llm, is_live_mode
print('is_live_mode:', is_live_mode())
r = call_llm([{'role': 'user', 'content': 'Reply with exactly: OK'}], max_tokens=10)
print(r)
"
```

Expected output shows `is_live_mode: True` and `used_mock=False`.

### 5. Run Demos & Exercises

**Run a live demo:**

```bash
python3 week_5/examples/module_1/01_prompt_vs_context.py
```

Look for `[LIVE LLM]` in the banner. To force offline mock mode, add `--mock`:

```bash
python3 week_5/examples/module_1/03_prefix_kv_cache_order.py --mock
```

**Run a student exercise:**

```bash
python3 week_5/examples/module_1/exercises/ex_01_broken_prefix_cache.py
```

Each exercise starts with an intentional bug marked `# BUG:` and fails an `assert` until you fix it and see `PASS:`.

**Viewing slides:**

The slide decks in `week_5/slides/` use [Marp](https://marp.app/) Markdown format. Open them in VS Code with the **Marp for VS Code** extension, or render them via `marp-cli`.

## Troubleshooting

- **Banner says `[MOCK FALLBACK (set OPENAI_API_KEY for live)]`:**
  - Confirm `.env` exists in the repo root (or `week_5/examples/`) and has a non-empty `OPENAI_API_KEY=...` with no extra quotes or spaces.
  - Make sure you are not passing `--mock`.
- **`RuntimeError: LLM API HTTP 401/403/404`:**
  - Verify `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `LLM_MODEL` all belong to the same provider and that your account has access to the configured model.
- **`ModuleNotFoundError: No module named 'dotenv'`:**
  - Activate your virtual environment and run `pip install -r requirements.txt`.
- **`NotOpenSSLWarning` from `urllib3` on macOS Python 3.9:**
  - Re-run `pip install -r requirements.txt` (it installs `urllib3<2` on Python < 3.10) or switch to Python 3.10+.

For more details and provider examples, see [week_5/examples/README.md](week_5/examples/README.md).
