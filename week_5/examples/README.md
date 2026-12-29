# Week 1: Applied Context Engineering — Live Examples & Student Exercises

Runnable Python demos and troubleshooting exercises for **Modules 1–6**. Every script uses **zero required third-party packages** (pure Python 3.10+ stdlib) and works with any **OpenAI-compatible Chat Completions API**.

## Quick Setup (Live LLM Mode)

    export OPENAI_API_KEY="your-api-key"
    export LLM_MODEL="gpt-4o-mini"                      # optional
    export OPENAI_BASE_URL="https://api.openai.com/v1"  # optional (OpenRouter, Ollama, vLLM)

For **local Ollama**:

    export OPENAI_API_KEY="ollama"
    export OPENAI_BASE_URL="http://localhost:11434/v1"
    export LLM_MODEL="llama3.2"

Without `OPENAI_API_KEY` (or with `--mock`), scripts fall back to a clearly labeled deterministic mock responder.

## Running Examples & Exercises

    python week_1/examples/module_1/01_prompt_vs_context.py
    python week_1/examples/module_1/03_prefix_kv_cache_order.py --mock
    python week_1/examples/module_1/exercises/ex_01_broken_prefix_cache.py

Optional: `pip install tiktoken` enables exact OpenAI tokenizer counts in `count_tokens_approx()`.

## Module Index

| Module | Topic | Examples | Exercises |
| --- | --- | --- | --- |
| `module_1` | Context Anatomy, Attention Physics & Token Economics | 6 scripts | 5 bugs |
| `module_2` | Prompt Engineering as Software Architecture | 6 scripts | 5 bugs |
| `module_3` | Retrieval, Grounding & Dynamic Context Assembly | 6 scripts | 5 bugs |
| `module_4` | Context Lifecycle, Memory Systems & Compaction | 6 scripts | 5 bugs |
| `module_5` | Tool Schemas, State Machines & Agentic Context | 6 scripts | 5 bugs |
| `module_6` | Caching, Latency, Security, Evals & Capstone | 6 scripts | 5 bugs |
