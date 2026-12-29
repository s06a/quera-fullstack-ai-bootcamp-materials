---
marp: true
theme: default
paginate: true
size: 16:9
header: "Applied Context Engineering | Module 3: Retrieval, Grounding & Dynamic Context Assembly"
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
# Module 3: Retrieval, Grounding & Dynamic Context Assembly
### Selecting, ranking, verifying, and packing the right evidence on every call

Focus: Chunking, hybrid search, reranking, conflict handling, citations, abstention, and multimodal context

---

## Learning Objectives
### Treating RAG as an end-to-end engineering pipeline

- **Frame** context selection as an information-retrieval (precision vs. recall) problem
- **Design** chunking strategies for prose, tables, and source code (including parent-child)
- **Combine** metadata filters, BM25 keyword search, dense vectors, and rerankers
- **Resolve** duplicates, stale docs, and conflicting policies with verifiable citation provenance
- **Pack** evidence to beat *lost in the middle* and handle "no-answer / abstain" cleanly
- **Budget** multimodal inputs (images, OCR/layout, bounding boxes, audio/video transcripts)

---

## Context Selection as an IR Problem
### Why "good RAG" is mostly good search engineering

Every retrieval step balances two competing goals:
- **Recall:** Did the *right* fact make it into our candidate pool? *(If retrieval misses it, the LLM cannot guess it.)*
- **Precision:** Are the *selected* chunks free of noise and distractions? *(Low precision triggers context rot and wrong citations.)*

**Classic mistake:** Blaming the LLM for hallucinating when retrieval actually pulled 3 irrelevant paragraphs and buried the real answer on page 12.

> **Debugging rule:** Always inspect the **exact retrieved chunks** before touching a single word of your prompt!

---

## End-to-End Retrieval & Assembly Pipeline
### Each stage has one clear job

```text
[Offline Ingestion]
  Docs / Code / PDFs -> Parse & Clean -> Chunk + Metadata -> Index (BM25 + Vectors)

[Online Query Path]
  User Query
    -> 1. ACL & Metadata Filter     (security + freshness!)
    -> 2. Hybrid Retrieve (Top 50)  (maximize recall)
    -> 3. Deduplicate & Resolve     (remove copies & stale docs)
    -> 4. Rerank (Top 5–8)          (maximize precision)
    -> 5. Pack & Cite               (order for attention + add IDs)
    -> LLM Call (with Abstain path)
```

---

## Chunking Basics: Why Naive Fixed Splits Break
### Chopping every 500 characters destroys meaning

What breaks when you blindly split by character count:
- A rule says *"Refunds are approved within 30 days..."* in Chunk 4, and *"...except for enterprise plans."* ends up in Chunk 5
- Table rows lose their column headers, turning `450` into a meaningless mystery number
- Python functions lose their class name, docstring, and decorators

> **Guiding principle:** Every chunk should be **self-contained enough** that a smart human reading only that chunk understands what it talks about.

---

## Semantic & Document-Structure Chunking
### Respect the author's natural boundaries first

Best-in-class baseline for manuals, wikis, and policies:
1. Split along structural headers (`#`, `##`, `###`), paragraphs, and list items
2. Keep tables intact (or split tables *with repeated header rows*)
3. Prepend a short **breadcrumb header** to every chunk

```text
[Doc: Refund Policy v4 | Updated: 2026-10-01 | Section: Annual Plans > Exceptions]
Annual plans are eligible for prorated refunds only within the first 14 days...
```

**Why breadcrumbs work wonders:** Both vector search *and* the LLM immediately know which document and section a sentence belongs to.

---

## AST & Code-Aware Chunking
### Never slice source code blindly in the middle of a function

```python
import ast

def chunk_python_functions(source: str, file_path: str) -> list[dict]:
    tree = ast.parse(source)
    lines = source.splitlines()
    chunks = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            snippet = "\n".join(lines[node.lineno - 1 : node.end_lineno])
            chunks.append({
                "id": f"{file_path}:{node.name}",
                "text": f"# File: {file_path}\n{snippet}",
                "symbol": node.name,
            })
    return chunks
```

Include file path, symbol name, and (when helpful) key imports so downstream code generation stays grounded.

---

## Hierarchical (Parent-Child) Chunking
### Search small for accuracy; return big for completeness

```text
Document
 └── Parent Chunk (Full section, ~800 tokens)  <-- Sent to the LLM!
      ├── Child A (~150 tokens)                 <-- Embedded & searched
      ├── Child B (~150 tokens)                 <-- Embedded & searched
      └── Child C (~150 tokens)                 <-- Embedded & searched
```

- **Why small children?** Short chunks match narrow queries cleanly (less topic dilution inside a single embedding).
- **Why big parents?** Once Child B matches, the LLM receives the *entire surrounding section*—including exceptions and footnotes!
- Deduplicate parents so two matching children from the same section don't pull the parent twice.

---

## Metadata Filtering Before Search
### Never ask vector similarity to enforce security or dates

Critical pre-retrieval filters:
- **Access Control (ACLs):** `tenant_id`, `role`, `visibility` — **mandatory** hard filters so User A never retrieves User B's document!
- **Status / Freshness:** `status == "active"`, `effective_date <= today`
- **Product / Domain Scope:** `product == "billing_v2"`, `language == "en"`

> **Common production bug:** Doing `top_k=5` globally and filtering out unauthorized docs *afterward*—leaving you with 0 results (or worse, leaking docs if a filter bug fires). Always filter *inside* the retrieval query.

---

## Hybrid Search: BM25 + Dense Retrieval
### Lexical precision meets semantic understanding

| Query Type | Dense Vector Search | BM25 (Keyword) | Winner |
| --- | --- | --- | --- |
| *"How do I stop my card from renewing?"* | Great (matches "cancel subscription") | Misses synonym mismatch | **Dense** |
| *"Error code `ERR_TLS_4092`"* | Often blurs unrelated errors | Exact token match | **BM25** |
| *"Customer ID `acct_98f2a` invoice"* | Poor on random IDs | Exact match | **BM25** |
| *"Best practices for team onboarding"* | Strong conceptual match | Partial overlap | **Dense** |

**Industry standard default:** Run **both** BM25 and dense search in parallel, then fuse their rankings.

---

## Reciprocal Rank Fusion (RRF) in Python
### Simple, robust rank blending with zero magic score scaling

BM25 scores (e.g., `14.7`) and cosine similarity (e.g., `0.81`) are on incompatible scales. **RRF combines *ranks*, not raw scores:**

```python
def rrf_fuse(ranked_lists: list[list[str]], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in ranked_lists:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return [doc_id for doc_id, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True)]

bm25_hits = ["doc_c", "doc_a", "doc_d"]
vector_hits = ["doc_a", "doc_b", "doc_c"]
print(rrf_fuse([bm25_hits, vector_hits]))  # ['doc_a', 'doc_c', 'doc_b', 'doc_d']
```

Documents appearing near the top of *both* lists naturally rise to the top.

---

## Reranking: The Precision Multiplier
### Retrieve broadly (fast), then rerank narrowly (accurate)

```text
Stage 1: Hybrid Search (BM25 + Dense)  -> fast over millions of docs -> Top 50
Stage 2: Cross-Encoder Reranker        -> reads query + chunk TOGETHER -> Top 6
Stage 3: LLM Generation                -> only sees 6 high-precision chunks!
```

- First-stage embeddings compress query and doc *separately* (fast, slightly blurry)
- A **reranker** compares query and chunk *side by side*—catching subtle negations, dates, and exact relevance
- **Tradeoff:** Adds ~50–250ms latency, so cap candidates (e.g., 30–60 chunks)

> **Biggest single RAG upgrade:** Teams stuck on vector-only Top-5 often see massive accuracy jumps just by adding Hybrid Search + a Reranker.

---

## Deduplication & Near-Duplicate Collapse
### Stop boilerplate from eating 4 of your 6 slots

Real enterprise corpora are full of duplicates:
- Draft, final, and archived copies of the same handbook
- Identical legal footers repeated across 200 pages
- Slack messages quoted in a Notion summary

Practical deduplication tactics:
- **Exact hash dedup** during ingestion (normalized text hash)
- **Canonical URL / doc-family grouping** at query time (max 1–2 chunks per identical doc version)
- **Content overlap check:** Skip a lower-ranked candidate if >75% of its tokens overlap with an already-selected higher-ranked chunk

---

## Conflict Resolution: Stale Docs vs. Superseding Policies
### Retrieval often surfaces two answers that disagree

When 2024's policy says *"30 days"* and 2026's policy says *"14 days"*, an LLM without provenance may flip a coin!

```python
def resolve_latest_policy(chunks: list[dict]) -> list[dict]:
    # Keep newest effective version per policy family; drop superseded drafts
    best_by_topic: dict[str, dict] = {}
    for ch in chunks:
        if ch.get("status") == "deprecated":
            continue
        topic = ch["policy_family"]
        prev = best_by_topic.get(topic)
        if prev is None or (ch["authority"], ch["effective_date"]) > (prev["authority"], prev["effective_date"]):
            best_by_topic[topic] = ch
    return list(best_by_topic.values())
```

If a genuine unresolved conflict remains, explicitly **instruct the model to surface both sources and flag the conflict** rather than silently picking one.

---

## Citation Provenance & Verifiable Grounding
### Make every claim auditable by humans and code

Tag every packed chunk with a short, stable ID:
```xml
<evidence id="C1" title="Refund Policy v4" date="2026-10-01">
Annual plans may be refunded within 14 days of purchase.
</evidence>
```

Require outputs to include structured citations:
```json
{
  "answer": "Annual plans qualify for a refund within 14 days [C1].",
  "citations": [{"id": "C1", "quote": "refunded within 14 days of purchase"}]
}
```

- **Deterministic post-check:** Verify that every cited `id` was actually in the context, and that every `quote` appears verbatim in that chunk!
- Short IDs (`C1`, `C2`) save tokens compared to long URLs or UUIDs.

---

## Packing & Ordering for Maximum Recall
### Match chunk order to Transformer attention physics

Given reranked chunks `[1st, 2nd, 3rd, 4th, 5th, 6th]`:
- **Naive order:** `1, 2, 3, 4, 5, 6` (risks burying mid-tier crucial docs)
- **Edge-biased packing (often stronger for long packs):** Place highest-ranked evidence at the **start and end**, lower-ranked in the middle (`[1, 3, 5, 6, 4, 2]`)
- **Exception:** When docs form a **chronological story or conversation**, preserve **time order** so cause-and-effect isn't scrambled!

Always put **query + citation instructions right after** the evidence block so recency reinforces grounding.

---

## Compressing Tables, Logs & Semi-Structured Evidence
### High information density beats raw verbose dumps

**Raw JSON array (expensive, noisy):**
```json
[{"plan": "Pro", "monthly_usd": 49, "seats": 5}, {"plan": "Team", "monthly_usd": 199, "seats": 25}]
```

**Compact Markdown table (fewer tokens, easier visual scanning):**
```markdown
| plan | monthly_usd | seats |
| --- | --- | --- |
| Pro | 49 | 5 |
| Team | 199 | 25 |
```

For logs: keep column headers, collapse repeated identical lines (`x142`), filter by request/trace ID and severity (`WARN`/`ERROR`), and preserve timestamps around the failure.

---

## Designing the "No-Answer / Abstain" State
### Saying "I don't know" is a feature, not a bug

Production assistants need **three distinct outcomes**, not two:
1. **Answered & grounded** (evidence supports the claim)
2. **Abstain — missing evidence** (*"I checked our docs and couldn't find X. Want me to escalate?"*)
3. **Refusal — policy/safety** (*"I can't help with that request."*)

**How to make abstention work reliably:**
- Set a **minimum reranker score threshold** (skip calling the LLM to answer if *no* chunk is even close!)
- Include **1–2 abstention examples** in few-shot/evals so the model practices declining unanswerable questions
- Avoid wording like *"Always try your best to answer every question"*

---

## Multimodal Context: Image Resolution Budgets
### Images are just expensive token grids

Most vision-capable LLMs slice images into patches/tiles and bill tokens based on **resolution**, not file size (KB).

- **Low-res mode / downscaled image:** Great for *"Is this a receipt or a photo of a dog?"* (very cheap)
- **High-res / cropped region:** Required for tiny invoice digits, dense charts, or UI buttons (much higher token cost)

**Production pattern — two-pass zoom:**
1. Inspect thumbnail at low resolution to locate the relevant section/table
2. Crop only that region at high resolution for accurate extraction

> **Common surprise:** Uploading 10 full-page 4K screenshots can silently blow through tens of thousands of tokens!

---

## OCR, Layout Hints & Bounding-Box References
### Pair vision with structured text when precision matters

For invoices, PDFs, forms, and engineering diagrams:
- **Vision alone** excels at charts, handwriting, arrows, and visual layout ("the box on the right")
- **OCR + layout engine** excels at crisp character accuracy (serial numbers, totals, table cells) and **bounding boxes** (`[x1, y1, x2, y2]`)
- **Best production combo:** Send **page image + extracted OCR/table text with box coordinates** so the model cross-checks visually and returns click-to-highlight boxes in your UI!

---

## Audio & Video Context: Transcripts & Keyframes
### Turn streams into searchable, timestamped text first

Sending raw video frames blindly burns massive budgets quickly. Build an indexed representation:

```text
[00:04:12 - 00:04:38 | Speaker: Maya]
"We're rolling out the new caching layer to 10% of EU traffic on Friday."
  -> Linked keyframe: frame_004m15s.jpg (architecture slide shown on screen)
```

Best practices:
- Run speech-to-text with **timestamps + speaker diarization**
- Detect **scene/slide changes** to pull only meaningful keyframes (not 1 frame/sec!)
- Chunk transcripts by topic/chapter with summary headers for fast hybrid retrieval

---

## Common Misconceptions & Student FAQ
### Avoiding the four biggest RAG traps

1. **"Long context windows make RAG obsolete."**  
   No. You still can't fit 10M company docs, enforce per-user ACLs, or avoid context rot without retrieval.
2. **"Bigger `top_k` (e.g., 40) is always safer."**  
   Only if your reranker cuts it back down to the best 5–8. Dumping 40 raw chunks hurts precision.
3. **"Adding a citation string `[C1]` proves the answer is truthful."**  
   Models can attach a real ID to a *wrongly summarized* sentence. Verify quotes + run faithfulness evals!
4. **"Cosine similarity > 0.7 means it's relevant."**  
   Embedding similarity varies wildly by model and query length—calibrate thresholds on *your* eval set.

---

## Production Readiness Checklist
### Module 3 gate before launching a grounded system

- [ ] Chunks preserve natural boundaries (headings, tables, AST functions) with source breadcrumbs
- [ ] ACLs, tenant IDs, and document status filters run **inside** the retrieval query (never post-filter only)
- [ ] Retrieval uses hybrid search (BM25 + dense) fused cleanly + a reranker for precision
- [ ] Deduplication and stale/superseding policy resolution prevent contradictory evidence dumps
- [ ] Chunks carry short stable IDs and citations are verified deterministically post-generation
- [ ] High-signal evidence is packed near window edges (or kept chronological when order matters)
- [ ] Explicit "abstain / missing evidence" path is tested with unanswerable queries
- [ ] Multimodal inputs use resolution/crop budgets and timestamped transcripts

---

## Summary & Mini-Lab Exercise
### Solid foundations before adding memory across turns

**Three core principles to remember:**
1. Retrieval determines the *ceiling* of faithfulness—debug chunks before prompts.
2. Search broadly with hybrid + filters, rerank narrowly, deduplicate, resolve conflicts, and cite verifiably.
3. Treat "no-answer" and multimodal resolution budgets as first-class design requirements.

**Hands-on Mini-Lab (30 min):**
Take 5 Markdown policy docs (include 1 deprecated older version!). Write a Python script that:
1. Chunks by `##` headings and prepends a breadcrumb (`doc | date | section`).
2. Combines a mock BM25 list and dense list using `rrf_fuse`.
3. Resolves the deprecated conflict, packs chunks with `<evidence id="C1">` tags, and checks that quoted citations match verbatim.

*Next: Module 4 — Context Lifecycle, Memory Systems & Compaction.*
