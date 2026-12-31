# Quera Fullstack AI Bootcamp | Week 5 to 7 Materials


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
- An API key for any OpenAI-compatible endpoint (required for all LLM demos).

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
from llm_client import call_llm
r = call_llm([{'role': 'user', 'content': 'Reply with exactly: OK'}], max_tokens=10)
print(r)
"
```

Expected output prints an `LLMResponse` with `text='OK'` and your active `model`.

### 5. Run Demos & Exercises

**Run a live demo:**

```bash
python3 week_5/examples/module_1/01_prompt_vs_context.py
```

Each demo and exercise starts with a detailed docstring explaining what it does and what to look for. The banner displays your active model name (e.g., `[deepseek-v4.1-flash]`).

**Run a student exercise:**

```bash
python3 week_5/examples/module_1/exercises/ex_01_broken_prefix_cache.py
```

Each exercise starts with an intentional bug marked `# BUG:` and fails an `assert` until you fix it and see `PASS:`.

**Viewing slides:**

The slide decks in `week_5/slides/` use [Marp](https://marp.app/) Markdown format. Open them in VS Code with the **Marp for VS Code** extension, or render them via `marp-cli`.

## Troubleshooting

- **`RuntimeError: OPENAI_API_KEY is not set`:**
  - Confirm `.env` exists in the repo root (or `week_5/examples/`) and has a non-empty `OPENAI_API_KEY=...` with no extra quotes or spaces, or export it in your shell.
- **`RuntimeError: LLM API HTTP 401/403/404`:**
  - Verify `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `LLM_MODEL` all belong to the same provider and that your account has access to the configured model.
- **`ModuleNotFoundError: No module named 'dotenv'`:**
  - Activate your virtual environment and run `pip install -r requirements.txt`.
- **`NotOpenSSLWarning` from `urllib3` on macOS Python 3.9:**
  - Re-run `pip install -r requirements.txt` (it installs `urllib3<2` on Python < 3.10) or switch to Python 3.10+.

For more details and provider examples, see [week_5/examples/README.md](week_5/examples/README.md).