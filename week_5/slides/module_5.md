---
marp: true
theme: default
paginate: true
size: 16:9
header: "Applied Context Engineering | Module 5: Tool Schemas, State Machines & Agentic Context"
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
# Module 5: Tool Schemas, State Machines & Agentic Context
### Engineering reliable tool-using agents that recover gracefully without blowing up the window

Focus: Tool schemas as context, lazy discovery, trajectory hygiene, sub-agent isolation, HITL, and idempotency

---

## Learning Objectives
### Moving from brittle "agent loops" to production workflows

- **Design** concise, high-signal tool schemas and recovery-teaching error messages
- **Scale** past 20+ tools using progressive disclosure / MCP-style capability registries
- **Prevent** trajectory pollution from stack traces, HTML dumps, and retry loops
- **Isolate** sub-agent contexts using map-reduce delegation and clean handoff contracts
- **Implement** human-in-the-loop approvals, idempotency ledgers, and crash-safe resumption

> **Mental model:** Think of an agent like a junior engineer on call: give it clean manuals, scoped permissions, concise logs, and a checklist—not root access and a 500-page dump.

---

## Tool Definitions *Are* Context
### Every tool schema costs tokens and shapes attention—even when unused

Common mistake: exposing 60 internal REST endpoints as giant JSON schemas on *every single turn*:
- **Token tax:** 60 verbose schemas can easily consume **8,000–20,000 tokens** *before the user even says hi*!
- **Decision confusion:** Overlapping tools (`search_docs`, `find_kb`, `query_wiki`) cause wrong tool selection
- **Cache impact:** Keep active tool definitions frozen in the prefix when possible (avoid toggling tool lists randomly per turn)

**Engineering rule:** Treat your tool catalog like a curated public API—minimal, orthogonal, and crystal clear.

---

## Anatomy of a High-Signal Tool Schema
### Good vs. bloated tool design

**Bloated (confusing, token-heavy):**
- `update_item_v2(data: dict)` — vague free-form dict, zero explanation of valid keys or side effects

**High-signal (concise, self-documenting):**
```json
{
  "name": "search_orders",
  "description": "Find customer orders by email or order_id. Read-only. Use get_order_details for line items.",
  "parameters": {
    "type": "object",
    "properties": {
      "email": {"type": "string", "description": "Exact email, e.g. 'alex@acme.com'"},
      "order_id": {"type": "string", "description": "Format ORD-12345"},
      "limit": {"type": "integer", "default": 5, "maximum": 20}
    }
  }
}
```

Notice: explicit read-only hint, concrete format example, built-in `limit` ceiling so one call never dumps 5,000 rows!

---

## Tool Descriptions That Prevent Misuse
### Answer three questions in 2–3 tight sentences

1. **What does it do?** (plus side effect: *read-only* vs. *sends email* vs. *charges card*)
2. **When should you use it—and NOT use it?** (disambiguate lookalike tools!)
3. **What exact parameter format does it expect?** (1 short example beats a paragraph)

```text
Good: "Fetch recent invoice PDFs for one customer_id (e.g. 'cus_9f2'). Read-only.
       For refund status, call get_refund_status instead."
```

> **API hygiene:** If you have to write a 300-word tool description to explain weird edge cases, **fix the tool wrapper in Python** instead of begging the model to memorize quirks.

---

## Error Messages That Teach Recovery
### Stop returning opaque `500 Internal Error` to an agent

An LLM only knows how to fix a tool call from the **error message returned to context**.

```python
# BAD: agent guesses blindly and loops 4 times
return {"error": "Invalid query"}

# GOOD: actionable, bounded, teaches the exact next valid call
return {
    "error": "INVALID_DATE_RANGE",
    "message": "start_date must be YYYY-MM-DD and at most 90 days before end_date.",
    "received": {"start_date": start_date, "end_date": end_date},
    "hint": "Retry with start_date >= '2026-09-30' or narrow your request.",
}
```

Also classify errors explicitly: **retryable** (rate limit/timeout) vs. **fix input** (validation) vs. **stop/escalate** (permission denied).

---

## Progressive Disclosure & Lazy Tool Loading
### Don't hand the agent all 100 tools at startup

When an enterprise system has dozens or hundreds of tools:

```text
Turn 1: Agent sees 3 core tools + 1 discovery tool: `find_tools(query)`
          |
          v  agent calls find_tools("create jira bug")
Turn 2: Load ONLY the 2 matching Jira tool schemas into context (or invoke via proxy)
          |
          v  agent executes `create_jira_issue(...)`
```

**Benefits:**
- Tiny, crisp startup context (huge token savings + sharper tool picking)
- Easy to enforce role-based access: discovery never even returns admin tools to non-admins!
- **Cache note:** Prefer *stable toolsets per mode/domain* when caching beats discovery overhead (e.g., load 8 tools for "billing mode" rather than changing tools on every turn).

---

## MCP-Style Capability Registries
### Decouple tool discovery, auth, and execution from your prompt

Modern protocol-driven architectures (like **Model Context Protocol / MCP** servers) organize capabilities cleanly:
- **Namespaces:** `github.get_pr`, `slack.post_message`, `billing.get_invoice` (prevents name collisions)
- **Scoped credentials:** Tool server holds OAuth/API secrets—**never** expose raw API keys inside the context window!
- **Version pinning:** Lock tool schemas per release so an upstream server adding 20 params doesn't silently bloat your prompt
- **Trust tagging:** Mark each server's output as `trusted_internal` vs. `untrusted_external`

---

## State Machines vs. Unbounded "While True" Loops
### Put deterministic guardrails around probabilistic choices

```text
[PLAN] -> [GATHER_EVIDENCE] -> [PROPOSE_ACTION] -> [APPROVAL] -> [EXECUTE] -> [DONE]
               |                       |                |
               +--> (max 5 calls)      +--> (invalid)   +--> (rejected -> [ABORTED])
```

Never ship `while not done: response = llm(...)` without:
- **Explicit step budget** (e.g., `max_steps = 8`)
- **Per-tool caps** (e.g., max 3 retries on search)
- **Allowed state transitions** (cannot enter `EXECUTE` before `APPROVAL` for destructive tools)
- **Graceful stop state** (summarize what was learned + what blocked completion)

---

## Trajectory Pollution: Why Long Runs Collapse
### Every noisy tool call lowers accuracy on every *future* turn

What happens in an unguarded 12-step agent trace:
- Step 2 dumps a 14 KB HTML page
- Step 4 hits a schema error and prints a 200-line Python traceback
- Step 6 runs `grep` returning 900 unrelated lines
- Step 9 tries to write the final answer while staring at 45 KB of garbage—forgetting Step 1's user constraint!

**Core design rule:** Filter, truncate, and project tool outputs **inside the tool wrapper**, *before* they ever enter the LLM's context window!

---

## Handling Stack Traces & Build Logs
### Keep the signal (error + app frames); drop the 200-line wall

```python
def compact_stack_trace(log_text: str, max_lines: int = 30) -> str:
    lines = log_text.splitlines()
    if len(lines) <= max_lines:
        return log_text
    head = lines[:10]
    tail = lines[-15:]
    # Preserve key error lines from the middle without dumping everything
    highlights = [ln for ln in lines[10:-15] if any(k in ln for k in ("Error:", "Exception:", "FAIL "))][:5]
    omitted = len(lines) - len(head) - len(tail) - len(highlights)
    return "\n".join([*head, f"... [{omitted} lines omitted; full log saved externally] ...", *highlights, *tail])
```

Always save the full raw log to disk/blob storage and return a short `log_id` in case a human or targeted follow-up tool needs to inspect one section.

---

## Handling HTML Dumps & Fat API Payloads
### Project only what the agent actually needs

- **Web pages:** Never pass raw `<script>`, `<style>`, navbars, or SVGs. Convert to **clean main-content Markdown** or a concise accessibility tree (buttons, inputs, links with short IDs).
- **REST/SQL payloads:** Wrap endpoints with **field projection** and **pagination caps**:

```python
def fetch_order_summary(order: dict) -> dict:
    # Drop 40 internal billing/metadata keys that pollute context
    return {
        "order_id": order["id"],
        "status": order["status"],
        "total_usd": order["total_cents"] / 100,
        "item_count": len(order["items"]),
        "created_at": order["created_at"][:10],
    }
```

---

## Preventing Retry Loops & Schema Validation Thrash
### Detect when an agent is spinning its wheels

Classic failure loop:
```text
call search_users(name="J. Doe") -> []
call search_users(name="J. Doe") -> []   # exact duplicate!
call search_users(name="J. Doe") -> []   # burning budget!
```

Add a lightweight **loop detector** in your orchestrator:
```python
import json

def check_duplicate_call(seen: dict[str, int], tool: str, args: dict, max_repeats: int = 2) -> bool:
    sig = f"{tool}:{json.dumps(args, sort_keys=True)}"
    seen[sig] = seen.get(sig, 0) + 1
    return seen[sig] > max_repeats
```

When triggered, inject a crisp system nudge: *"You already called this with identical args. Try a different strategy or ask the user for clarification."*

---

## Sub-Agent Context Isolation
### Give focused jobs their own clean context window

**Why one mega-agent degrades:** Asking one agent to read 15 files, inspect logs, run tests, check security policy, and draft release notes jams everything into one giant noisy trace.

**Better: isolated sub-agents (orchestrator-worker):**
```text
Orchestrator (small, clean context: tracks goal + final plan)
  ├── Sub-agent 1: Reads auth module     -> returns 10-line summary
  ├── Sub-agent 2: Analyzes failing log  -> returns root-cause JSON
  └── Sub-agent 3: Checks API schema     -> returns compatibility report
```

Each sub-agent starts fresh, does dirty noisy reading *inside its throwaway window*, and returns **only distilled signal**!

---

## Map-Reduce Delegation Pattern
### Parallelize heavy reading without overflowing one window

```python
from concurrent.futures import ThreadPoolExecutor

def map_reduce_audit(docs: list[str], map_worker, reduce_synthesizer) -> str:
    # MAP: independent fresh context per doc (safe to run in parallel!)
    with ThreadPoolExecutor(max_workers=4) as pool:
        findings = list(pool.map(map_worker, docs))
    # Filter out empty/clean findings before reduce
    flagged = [f for f in findings if f["has_issue"]]
    # REDUCE: small, high-signal final synthesis
    return reduce_synthesizer(flagged)
```

> **Production bonus:** Because map calls run independently, latency drops to the slowest single chunk instead of summing all 20 chunks!

---

## Clean Handoff Contracts Between Agents
### Pass structured artifacts—never forward giant raw transcripts

A crisp handoff object between Agent A and Agent B:
```json
{
  "task": "Verify whether retry timeout fix affects billing webhook",
  "immutable_goal": "Keep p95 latency under 300ms with zero duplicate charges",
  "facts_confirmed": [
    {"claim": "Webhook retries 3x with exponential backoff", "source": "billing/hooks.py:42"}
  ],
  "constraints": ["Do not modify database schema"],
  "open_questions": ["Is idempotency key checked before charging?"],
  "artifacts": ["diff_patch_07"]
}
```

> **Common trap:** Passing `full_chat_history` to every sub-agent completely destroys the isolation benefit—and multiplies token bills!

---

## Preventing "Telephone Game" Drift Across Agents
### Keep facts faithful across multi-hop handoffs

Every time Agent A paraphrases to Agent B who paraphrases to Agent C, nuance erodes:
- `"might be a race condition"` -> `"is a race condition"` -> `"confirmed DB corruption!"`

Three simple safeguards:
1. **Anchor the original goal** verbatim in every handoff (`immutable_goal`)
2. **Require source pointers + exact quotes** for key claims (not bare summaries)
3. **Use structured confidence tags** (`confirmed_by_tool` vs. `hypothesis`)

Keep agent chains **shallow** (usually 1–2 hops deep); deep chains of 6 chatting agents amplify errors and latency fast.

---

## Human-in-the-Loop (HITL) Approval Architecture
### Pause safely, show exact side effects, resume cleanly

Never block a Python web worker sleeping for 20 minutes waiting for a human click!

```text
Agent proposes side effect (e.g., refund $450)
  -> Serialize run state + pending_action to DB (status = "AWAITING_APPROVAL")
  -> Return immediately; notify human in Slack/UI with exact preview
  -> Human clicks Approve / Reject / Edit
  -> New worker reloads run state + executes approved action + resumes agent
```

**Approval UX rule:** Show the **exact structured parameters** (`customer`, `amount`, `reason`)—never just *"Approve agent action?"*

---

## Idempotency & Side-Effect Ledgering
### Network timeouts must NEVER double-charge a customer

Agents retry. Webhooks replay. Workers crash right *after* sending an email and right *before* saving the checkpoint!

```python
def execute_with_ledger(ledger: dict, idempotency_key: str, fn, *args, **kwargs):
    if idempotency_key in ledger:
        return ledger[idempotency_key]  # Already executed: replay cached result!
    result = fn(*args, **kwargs)        # Pass key downstream to Stripe/API too
    ledger[idempotency_key] = result
    return result
```

Use deterministic keys like `f"{run_id}:{step_num}:{tool_name}"` and persist the ledger in a transactional database—not in-memory Python dicts.

---

## Resuming Across Process Restarts
### Design agent runs like durable workflows

Minimum durable checkpoint stored after every step:
```json
{
  "run_id": "run_9021",
  "status": "PAUSED_AWAITING_APPROVAL",
  "step": 4,
  "state_machine_node": "APPROVAL",
  "pinned_goal": "Issue refund if duplicate charge confirmed",
  "messages": [],
  "side_effect_ledger_ref": "ledger_9021",
  "schema_version": "agent_v3"
}
```

**Before resuming after a restart:**
- Check `schema_version` (don't blindly load incompatible old states into new code)
- Re-check live freshness if hours elapsed (did the order already get refunded manually?)

---

## Common Misconceptions & Student FAQ
### Real-world lessons from shipping agentic systems

1. **"Giving an agent 40 tools makes it more capable."**  
   Usually makes it slower, costlier, and worse at picking the right tool. Keep active tools focused or use progressive disclosure.
2. **"Multi-agent roleplay ('CEO, PM, Coder, QA') always beats a single agent."**  
   Only split agents when you genuinely gain **context isolation**, **parallelism**, or **distinct permissions/models**.
3. **"Tool errors are rare edge cases."**  
   In production, bad arguments, timeouts, and partial payloads happen constantly—design error messages as first-class UX.
4. **"Prompting 'please be careful before charging' equals safety."**  
   Enforce HITL approvals, permission scopes, and idempotency keys *in deterministic code*.

---

## Case Study: Incident-Response Agent Under Real Failures
### Combining every Module 5 principle

**Task:** Triage a production 503 spike and draft/execute a rollback proposal.

- **Scoped tools:** Read-only metrics/logs tools upfront; `trigger_rollback` gated behind HITL approval
- **Payload hygiene:** Log tool returns top 25 error lines + spike window summary + `log_id` (not 200k raw lines)
- **Sub-agent isolation:** Parallel read-only workers check (a) recent deploys, (b) DB CPU/locks, (c) upstream status
- **Recovery & safety:** State machine capped at 8 steps; duplicate-call guard stops looping queries; human sees exact deploy SHA + impact before approving rollback with idempotency key

---

## Production Readiness Checklist
### Module 5 gate before shipping tool-using agents

- [ ] Active tool schemas are concise, orthogonal, read/write labeled, and bounded with `limit` defaults
- [ ] Large tool catalogs use progressive disclosure / MCP-style namespaces + version pinning
- [ ] Tool errors return structured, actionable recovery hints + retry classification
- [ ] Stack traces, HTML, and fat JSON payloads are trimmed/projected *before* entering context
- [ ] Explicit state machine enforces step caps, transition rules, and duplicate-call loop detection
- [ ] Sub-agents run in isolated windows and pass compact structured handoffs with quoted evidence
- [ ] Destructive/external actions require HITL approval with exact parameter previews
- [ ] Side effects use durable idempotency ledgers and versioned restart checkpoints

---

## Summary & Mini-Lab Exercise
### Final stop ahead: Caching, Security, Evals & Capstone

**Three core principles to remember:**
1. Tool schemas and tool errors are part of your context UX—optimize them like prompts.
2. Clean, isolated trajectories beat giant messy agent loops (filter outputs, cap steps, delegate cleanly).
3. Enforce approvals, state transitions, and idempotency in *deterministic code*, never vibes.

**Hands-on Mini-Lab (30 min):**
Wrap a mock `query_logs` tool in Python:
1. Return a concise error hint when date ranges exceed 30 days.
2. Compact outputs > 30 lines using `compact_stack_trace` while storing the full log by `log_id`.
3. Add a duplicate-call detector and a simple idempotency ledger around a mock `post_slack_alert` action.

*Next: Module 6 — Caching, Latency, Security, Evals & Capstone.*
