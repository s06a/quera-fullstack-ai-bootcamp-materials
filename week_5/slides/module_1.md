---
marp: true
theme: default
paginate: true
size: 16:9
header: "Applied Context Engineering | Module 1: Context Anatomy, Attention Physics & Token Economics"
footer: "Week 1 · Production AI Systems"
style: |
  section {
    font-size: 24px;
    padding: 40px 56px;
  }
  h1 {
    font-size: 40px;
    margin-bottom: 0.25em;
  }
  h2 {
    font-size: 32px;
    margin-bottom: 0.15em;
  }
  h3 {
    font-size: 20px;
    color: #4b5563;
    font-weight: 500;
    margin-top: 0;
    margin-bottom: 0.75em;
  }
  pre {
    font-size: 17px;
  }
  table {
    font-size: 19px;
  }
  blockquote {
    border-left: 5px solid #2563eb;
    background: #eff6ff;
    padding: 10px 16px;
    margin: 12px 0;
    font-size: 20px;
  }
  section.lead {
    position: relative;
  }
  section.lead img[alt="Quera Bootcamp Logo"] {
    position: absolute;
    top: 36px;
    right: 56px;
    width: 140px;
    height: auto;
    margin: 0;
  }
---

<!-- _class: lead -->
<!-- _header: "" -->
![Quera Bootcamp Logo](assets/quera_bootcamp_logo.png)
# Module 1: Context Anatomy, Attention Physics & Token Economics
### From writing clever prompts to engineering reliable, cost-aware LLM systems

Prerequisites: Basic Python & familiarity with calling an LLM API  
Focus: Intuitive mental models, zero heavy math, production engineering patterns

---

## Learning Objectives
### What you will be able to design, debug, and budget after Module 1

- **Separate** a *prompt* from the full *runtime context* sent on every API call
- **Explain** Transformer behaviors that break production apps (KV cache, positional bias, *lost in the middle*, context rot)
- **Reason** about advertised vs. effective context windows without blindly trusting spec sheets
- **Spot** tokenization edge cases across code, JSON, whitespace, and multilingual text
- **Model** latency (TTFT, decode speed) and token cost before shipping a feature

> **Course mindset:** Treat the context window like RAM + CPU cache in systems engineering—finite, expensive, shared, and sensitive to layout.

---

## Defining the Stack: Prompt vs. Context
### A prompt is one artifact; context is the entire runtime payload

| Concept | What it means | Changes per request? | Owned by |
| --- | --- | --- | --- |
| **Prompt** | Reusable instructions, role, tone, rules, and examples | Rarely (versioned like code) | Product / AI Engineer |
| **Context** | Everything the model sees at inference time: prompt + state + history + RAG + tools + metadata | Every single turn | Context Assembly Pipeline |

**Key takeaway:** A great prompt inside a messy, bloated, or stale context still fails in production.

> **Common misconception:** "Our model got dumber after launch." Usually the *prompt* stayed constant while live *context* quietly grew noisier.

---

## Anatomy of a Production Context Payload
### Six distinct layers packed into one flat token stream

```text
+------------------------------------------------------------------+
| 1. System Policy & Persona        (static, highest trust)        |
| 2. Tool / Function Schemas        (static per agent version)     |
| 3. Runtime Metadata               (tenant, locale, date bucket)  |
| 4. Retrieved Documents (RAG)      (dynamic, lower trust)         |
| 5. Conversation / Task History    (growing, compacted over time) |
| 6. Current User Message / Trigger (latest turn, high recency)    |
+------------------------------------------------------------------+
```

**Why layering matters:** Each layer has a different *change frequency*, *trust level*, and *token cost profile*.

---

## The Payload in Python
### Every LLM call is just assembling a structured list of messages

```python
from dataclasses import dataclass

@dataclass
class ContextPayload:
    system_policy: str
    tool_schemas: list[dict]
    runtime_metadata: str
    retrieved_docs: list[str]
    history: list[dict]
    user_query: str

    def to_messages(self) -> list[dict]:
        docs_block = "\n\n".join(self.retrieved_docs)
        return [
            {"role": "system", "content": self.system_policy},
            {"role": "system", "content": f"Context:\n{self.runtime_metadata}\n{docs_block}"},
            *self.history,
            {"role": "user", "content": self.user_query},
        ]
```

**Engineering habit:** Build context explicitly with typed structures—never concatenate random strings across 5 files.

---

## Mental Model: The Stateless Function Call
### LLMs do not have built-in session memory

```text
Request 1:  llm( [sys, user_1] )                     -> assistant_1
Request 2:  llm( [sys, user_1, assistant_1, user_2] ) -> assistant_2
Request 3:  llm( [sys, user_1, ..., user_3] )         -> assistant_3
```

- Every API call starts from a blank slate (ignoring server-side KV caching, which is only a speed optimization)
- "Memory" in chatbots is **your application re-sending previous text**
- Cost scales with the *entire* conversation re-sent each turn—not just the new sentence

> **Common student question:** "If I ask a follow-up, does it only bill me for my 5 new words?" **No.** Unless cached, you pay for input tokens across the full context every time.

---

## Inside the Stack: What Each Layer Actually Holds
### Know what competes for space inside your window

- **System state:** Active user plan, feature flags, open ticket status, workflow step
- **History:** Prior user/assistant turns, or compacted summaries of earlier turns
- **Retrieved docs:** Help-center chunks, database rows, code snippets, policies
- **Tool outputs:** API JSON responses, SQL rows, stack traces, search results
- **Schemas:** Input/output JSON schemas for tools and structured responses
- **Runtime metadata:** Language, timezone, permissions, current date

**Production surprise:** Tool outputs and JSON schemas frequently consume **40–70%** of the token budget while developers stare only at the 20-line system prompt.

---

## Transformer Mechanics That Matter to Engineers
### Zero math—just the three behaviors that affect app design

1. **All-to-all comparison (Self-Attention):** Each token looks back at earlier tokens to decide what matters. More irrelevant tokens = more competition for attention.
2. **Causal order (Left-to-Right):** The model generates one token at a time; each new token attends to everything before it, never to future tokens.
3. **Finite representation budget:** Inside the network, each token gets compressed into fixed-size internal notes. Stuffing 100k tokens stretches attention thin.

**Software analogy:** Think of a human engineer reading a 200-page incident packet before answering one question—more pages increase distraction even if they can technically read them all.

---

## Prefill vs. Decode: Two Totally Different Workloads
### Why reading 50k tokens feels different from writing 200 tokens

```text
PREFILL (reads your input)             DECODE (writes the reply)
[t1][t2][t3][t4][t5]...[t50000]        [out1] -> [out2] -> [out3] -> ...
Processed together in parallel         Generated strictly one token at a time
Bottleneck: GPU compute                Bottleneck: GPU memory bandwidth
User metric: Time to First Token       User metric: Tokens per second (stream)
```

- **Prefill** is usually parallel and fast up to a point, then gets expensive as context grows
- **Decode** feels slow per token because every single token reloads model weights
- **Design rule:** Shorten *input* to fix slow first-token wait; shorten *output* to fix long streaming duration

---

## KV Cache Fundamentals
### Reusing the model's "reading notes" across requests

When the model reads tokens during prefill, it computes reusable notes called the **Key-Value (KV) cache**.

```text
Call 1: [ SYSTEM ][ TOOLS ][ USER A ]   --> computes KV for all 3
Call 2: [ SYSTEM ][ TOOLS ][ USER B ]   --> REUSES KV for SYSTEM + TOOLS!
                                            only computes KV for USER B
```

- Works on **exact token prefixes** starting from token #1
- One changed character near the top invalidates *everything after it*
- Lowers both **Time to First Token (TTFT)** and **input token billing** on providers with prompt caching

> **Misconception:** "Caching matches similar paragraphs anywhere in the prompt." **No.** Prefix KV caching requires an *exact byte/token prefix match* from the start.

---

## Prefix Locality in Practice
### Put stable content first, volatile content last

```python
# BAD: timestamp at the top breaks KV cache on every single call
def build_bad_system_prompt(user_id: str, now_iso: str, policy: str) -> str:
    return f"Request time: {now_iso}\nUser: {user_id}\n\n{policy}"

# GOOD: immutable policy first; volatile fields pushed to the end
def build_good_messages(policy: str, user_id: str, now_iso: str, query: str) -> list[dict]:
    return [
        {"role": "system", "content": policy},  # 100% cacheable across all users
        {
            "role": "user",
            "content": f"Metadata: user={user_id}, time={now_iso}\n\nQuestion: {query}",
        },
    ]
```

**Production win:** Teams routinely cut input cost and TTFT dramatically just by moving timestamps, request IDs, and user names below static instructions.

---

## Positional Encoding Behavior
### Why token position changes what the model notices

Modern LLMs attach positional signals to every token so they know *"A came before B"* and *"A is close to B"*.

Three practical consequences for engineers:
- **Primacy:** Very early tokens (system policy, opening context) get strong visibility
- **Recency:** Tokens right before generation (latest user message, final instructions) dominate tone and formatting
- **Distance decay:** Linking two facts separated by 40,000 tokens of noise is harder than linking them 200 tokens apart

> **Student question:** "Does position affect factual recall even if the model supports 128k tokens?" **Yes.** Position shapes attention weight long before you hit the hard context limit.

---

## "Lost in the Middle"
### Retrieval accuracy often forms a U-shaped curve

```text
Recall Accuracy
High |  ***                                   ***
     |   ***                                 ***
     |     ***                             ***
Low  |       *******************************
     +------------------------------------------->
        Start          Middle            End
        (High)        (Weaker!)         (High)
```

- First observed prominently in long-context QA benchmarks: models excel at facts near the **beginning** or **end**, and miss facts buried in the **middle**
- Even newer long-context models improve on this but **do not eliminate it** under heavy distractors
- **Mitigation:** Put critical rules and highest-ranked evidence at the edges; bury low-priority background never (better yet, drop it)

---

## Context Rot: When More Tokens Hurt Quality
### Accuracy degrades smoothly as noise fills the window

What **context rot** looks like in real apps:
- Early turn: model follows your policy and cites exact numbers
- Turn 15 (after 30k tokens of logs & stale search results): model forgets a constraint, hallucinates an old value, or copies a wrong format from turn 6

Three root causes:
1. **Distractors:** Similar-looking outdated docs compete with the right doc
2. **Instruction dilution:** 500 tokens of rules drown inside 50,000 tokens of tool output
3. **Self-conditioning:** One small mistake in assistant history biases future turns

**Rule of thumb:** Add tokens *only* when they carry high signal-to-noise value.

---

## Advertised vs. Effective Context Length
### Marketing spec sheets are not reliability guarantees

```text
Advertised limit:   |------------------------------------------ 200k tokens --|
Simple lookup:      |---------------------------------- ~128k (often okay) ----|
Multi-hop reasoning:|---------------- ~16k–32k (strongest zone) -------------|
Strict rule checks: |---------- ~8k–24k (watch closely) -----------------------|
```

- **Advertised length:** The max tokens the API accepts without throwing an error
- **Effective length:** The token budget where *your specific task* still hits its quality target
- A model finding one random passphrase in 100k tokens (*needle-in-a-haystack*) is **much easier** than synthesizing 5 conflicting contracts across 100k tokens

> **Production discipline:** Always test your real task at 2x your expected peak token length before declaring a context window "safe."

---

## Tokenization Basics: Models Don't See Words
### Text is chopped into subword IDs before the model ever runs

Rough English rule of thumb: **1 token ≈ 4 characters ≈ 0.75 words** (varies by model and language).

```text
"engineering"   ->  ["engine", "ering"]        (2 tokens)
"unbelievable"  ->  ["un", "believ", "able"]   (3 tokens)
"2026-12-29"    ->  ["2026", "-", "12", "-", "29"]  (5 tokens!)
"  return True" ->  ["  ", "return", " True"]  (leading spaces matter)
```

- Common words = 1 token
- Rare words, variable names, identifiers, and punctuation = many tokens
- **Never** measure budgets using `len(text.split())`—always use the model's tokenizer

---

## Tokenization Edge Cases: Code & JSON Whitespace
### Pretty-printing can quietly burn 20–40% of your token budget

```python
import json

record = {
    "user_id": "usr_982341",
    "status": "active",
    "roles": ["admin", "billing_viewer"],
    "region": "us-east-1",
}

pretty_json = json.dumps(record, indent=4)              # extra newlines + spaces
compact_json = json.dumps(record, separators=(",", ":")) # minimal punctuation

print("Pretty chars:", len(pretty_json))   # ~142 chars
print("Compact chars:", len(compact_json)) # ~94 chars
```

- Deeply nested JSON with `indent=4` wastes thousands of tokens on whitespace across arrays
- For **input payloads**, compact JSON (or Markdown tables) usually saves tokens *without* hurting accuracy
- **Caveat:** Test on your model! Very dense minified syntax can occasionally reduce comprehension on tiny models

---

## Tokenization Edge Cases: Multilingual & Special Strings
### Same meaning, wildly different token bills

| Content Type | Example | Surprise |
| --- | --- | --- |
| **English prose** | `"The server is down"` | Compact (~4 tokens) |
| **Non-Latin scripts** | Persian, Arabic, Hindi, Thai | Often **2x–4x more tokens** than English on English-heavy tokenizers |
| **UUIDs / Hashes** | `"550e8400-e29b-41d4-..."` | 15–25 tokens for a single ID |
| **Base64 / URLs** | Long signed S3 URLs | Can explode into **hundreds of tokens** of garbage |
| **Repeated delimiters** | `"======================"` | Keep visual dividers short |

**Production fix:** Replace raw UUIDs with short local aliases (`DOC_1`, `USR_A`) in context, and strip signed query strings from URLs before sending them to the model.

---

## Latency & Cost Metrics That Users Actually Feel
### Know the three numbers on every production dashboard

| Metric | Plain-English Meaning | Primarily Driven By |
| --- | --- | --- |
| **TTFT** (Time to First Token) | Pause before the spinner produces text | Input tokens (prefill), cache misses, queue wait |
| **TPOT / ITL** (Time Per Output Token) | Smoothness/speed while streaming | Model size, decode batch load |
| **Total Latency** | Complete answer time | `TTFT + (output_tokens * TPOT)` |

**Cost asymmetry:** Output tokens are commonly **3x–10x more expensive** per token than input tokens, and cached input tokens can be **50–90% cheaper** than uncached input.

---

## Quick Context Budget Calculator in Python
### Turn token economics into a unit-tested guardrail

```python
def estimate_request_cost(
    uncached_input: int,
    cached_input: int,
    output_tokens: int,
    price_in_per_m: float = 3.00,
    price_cached_per_m: float = 0.30,
    price_out_per_m: float = 15.00,
) -> float:
    return (
        (uncached_input / 1_000_000) * price_in_per_m
        + (cached_input / 1_000_000) * price_cached_per_m
        + (output_tokens / 1_000_000) * price_out_per_m
    )

# Illustrative pricing comparison for 100k monthly requests
bad_cost = estimate_request_cost(uncached_input=25_000, cached_input=0, output_tokens=600)
good_cost = estimate_request_cost(uncached_input=3_000, cached_input=8_000, output_tokens=300)
print(f"Unoptimized: ${bad_cost:.4f}/req | Optimized: ${good_cost:.4f}/req")
```

*Numbers are illustrative—plug in your provider's current rate card.*

---

## Common Misconceptions & Student FAQ
### Clearing up four traps before they hit production

1. **"If the API accepts 200k tokens, I should pass all docs to avoid missing one."**  
   Wrong. Extra irrelevant docs raise cost, slow TTFT, trigger *lost in the middle*, and induce context rot.
2. **"Character count is good enough to estimate tokens."**  
   Wrong for code, JSON, IDs, and non-English scripts. Always use the real tokenizer or API token counter.
3. **"System instructions are immune to dilution."**  
   Wrong. A 50k-token dump of chatty text weakens adherence to a 5-line system rule.
4. **"Shorter prompts always mean cheaper apps."**  
   Not if a vague prompt causes the model to ramble for 2,000 expensive output tokens or retry 3 times.

---

## Production Anti-Patterns vs. Fixes
### Symptoms you will actually see on-call

| Anti-Pattern | Symptom | Fix |
| --- | --- | --- |
| Timestamp / UUID at top of system prompt | Cache hit rate stuck at 0% | Move volatile fields to the end of the user turn |
| Pretty-printed API responses in context | High token bills, truncated history | Compact JSON or project only needed fields |
| Unbounded chat history replay | Turn 20 forgets Turn 1 goal | Token-budgeted window + summary + pinned facts |
| Dumping raw HTML/signed URLs | Random hallucinations + slow TTFT | Clean to structured Markdown/text; strip tracking params |
| Measuring limits by word count | Sudden context-overflow 400 errors | Tokenize exact payload + reserve output headroom |

---

## Case Study: Fixing a Slow, Forgetful Support Copilot
### Applying Module 1 diagnostics to a real pipeline

**Before (28,000 uncached input tokens/call, TTFT 4.2s, frequent wrong policy):**
- System prompt started with `ticket_id` and `current_timestamp`
- Included all 40 past emails with quoted reply chains and HTML signatures
- Appended 12 full KB articles verbatim in random order

**After (6,500 tokens total, 4,000 cached, TTFT 0.9s, higher accuracy):**
- Static policy + tool schemas frozen at prefix for KV-cache hits
- Stripped HTML signatures & duplicate quoted email threads
- Selected top 4 relevant KB chunks, placed key policy rule near start and end
- Added strict token budget assertions before every API call

---

## Production Readiness Checklist
### Module 1 gate before shipping any LLM feature

- [ ] Prompt instructions and dynamic runtime context are cleanly separated in code
- [ ] Static layers (system policy, tool schemas) sit strictly before volatile per-request data
- [ ] Hard token budgets exist for each context layer **plus** reserved output headroom
- [ ] Token counting uses the target model's tokenizer (including multilingual/code traffic)
- [ ] No raw signed URLs, base64 blobs, or indented JSON bloat enter the window
- [ ] Accuracy is benchmarked at **peak expected length**, not just short happy-path examples
- [ ] Dashboards track input tokens, cached tokens, output tokens, and TTFT p50/p95

---

## Summary & Mini-Lab Exercise
### Solidify your mental model before Module 2

**Three core principles to remember:**
1. Context is an assembled runtime product—not just a static prompt string.
2. Attention is finite and position-sensitive: keep prefixes stable, edges high-signal, and noise low.
3. Tokenization drives both quality and unit economics (TTFT, cache hits, output cost).

**Hands-on Mini-Lab (30 min):**
Take any real API response JSON + a short system prompt. Write a Python script to:
1. Count tokens for pretty JSON vs. compact JSON vs. field-projected Markdown table.
2. Move a changing timestamp from the top of the prompt to the end and inspect the shared prefix length.
3. Compute monthly cost difference at 100k requests.

*Next: Module 2 — Prompt Engineering as Software Architecture.*
