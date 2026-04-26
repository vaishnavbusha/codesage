# CodeSage — AST-Aware Agentic RAG over GitHub Repos

## Context

The user is an early-career engineer building a portfolio for AI / ML Engineer roles. Their existing projects are classical ML (churn, real-estate price prediction, predictive maintenance) — they will not differentiate them in the 2026 market where recruiters look for production-grade GenAI signals (RAG, agents, CRAG self-correction, evaluation, deployment).

**CodeSage** is a deliberately differentiated RAG project: instead of "another PDF chatbot," it answers questions about *any GitHub repo* using **AST-aware code chunking**, a **LangGraph agent** with tool use, **CRAG self-correction**, and a **Ragas evaluation harness** with before/after numbers. The goal is a portfolio centerpiece that signals seniority on the highest-paid 2026 skills.

**Build location:** `/Users/vaishnavbusha/AI/codesage/` (greenfield)

## Working style — learn-as-we-build (non-negotiable)

The user is building this **to learn**, not just to ship. Execution rules:

- **One small step at a time.** Each step is one concept, one file (or one small change). Stop and wait for "next" / "go on" before continuing.
- **Explain before coding.** Each step opens with: *what we're building, why, what the alternatives are, what to watch for.* Tie to interview talking points.
- **Pause for questions.** Don't continue until the user has had a chance to ask.
- **Commit reminders.** Proactively remind to `git commit` after each working step, and `git push` at natural milestones (end of phase, end of session). Don't bulk-commit later.
- **Plan approval = direction approval, not execution permission.** Each step is still its own check-in.

## Locked decisions

| Concern | Choice | Why |
|---|---|---|
| LLM | OpenAI `gpt-4o-mini` (grading) + `gpt-4o` (synthesis) | User has key; cheap grader / strong writer split |
| Embeddings | `BAAI/bge-small-en-v1.5` (sentence-transformers) | Free, 384-dim, strong on code |
| AST parser | Python stdlib `ast` for v1 | Zero native deps (HF Spaces friendly), `ast.get_source_segment` gives exact source. Defer tree-sitter to v2 multi-lang. |
| Vector DB | ChromaDB (local persistent) | Simplest production-grade option |
| Agent | LangGraph | User already learned LangGraph — reuse skill |
| Backend | FastAPI | Standard |
| UI | Streamlit (v1) | Fast to ship; visual CRAG trace panel |
| Eval | Ragas | Industry-standard metrics |
| Sandbox / run-code | **Stubbed in v1**, gated by `ENABLE_CODE_EXEC=false` | Subprocess is unsafe; e2b.dev / modal.com is the credible v2 path |
| Web fallback | Tavily (restricted to docs domains) | Avoids noisy general web |
| Deploy | HuggingFace Spaces (Streamlit) | Free, recruiter-friendly URL |

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│  Streamlit UI  ──▶  FastAPI  ──▶  LangGraph Agent           │
│      │                                                        │
│      └─ shows live CRAG trace (retrieval grade, retries)     │
└──────────────────────────────────────────────────────────────┘
        Agent state: {query, ctx, grade, retries≤2, answer}
                              │
   ┌──────────┬──────────────┼──────────────┬──────────────┐
   ▼          ▼              ▼              ▼              ▼
 retrieve   grade        rewrite_query   web_fallback   generate
(Chroma)  (gpt-4o-mini  (on ambiguous)  (Tavily,       (gpt-4o,
          structured     LangGraph       docs only)     w/ citations)
          out)           edge)
```

## Project layout

```
codesage/
├── README.md                       ← eval table + arch diagram + limitations
├── pyproject.toml                  ← uv-managed, pinned
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── Makefile                        ← make ingest / make eval / make run
├── src/codesage/
│   ├── __init__.py
│   ├── config.py                   ← env, paths, model names
│   ├── ingestion/
│   │   ├── repo_loader.py          ← gitpython clone/pull
│   │   └── chunkers/
│   │       ├── base.py             ← BaseChunker ABC + registry
│   │       └── python_ast.py       ← stdlib ast, see "chunk spec" below
│   ├── embeddings/
│   │   └── bge.py                  ← sentence-transformers wrapper
│   ├── store/
│   │   └── chroma_store.py         ← persistent client, per-repo collection
│   ├── retrieval/
│   │   └── retriever.py            ← vector search + sibling-part hydration
│   ├── agent/
│   │   ├── state.py                ← TypedDict AgentState
│   │   ├── graph.py                ← LangGraph wiring
│   │   ├── nodes/
│   │   │   ├── retrieve.py
│   │   │   ├── grade.py            ← CRAG grader, structured output
│   │   │   ├── rewrite.py
│   │   │   ├── web_fallback.py     ← Tavily, allowlisted domains
│   │   │   └── generate.py         ← final answer + citations
│   │   ├── tools/
│   │   │   ├── code_search.py
│   │   │   ├── git_history.py      ← gitpython blame/log
│   │   │   └── run_code.py         ← stub w/ flag, returns NotImplemented
│   │   └── prompts.py
│   ├── eval/
│   │   ├── datasets/
│   │   │   └── build_dataset.py    ← synthetic Q/A from docstrings
│   │   ├── runners/
│   │   │   └── ragas_runner.py     ← faithfulness, ctx_precision/recall, answer_relevancy
│   │   └── reports/                ← markdown w/ baseline-vs-CRAG table
│   ├── api/
│   │   ├── main.py                 ← FastAPI app
│   │   └── routes.py               ← /ingest, /query, /repos
│   └── ui/
│       └── streamlit_app.py        ← chat + CRAG trace panel
├── tests/                          ← pytest, per-module
├── data/repos/                     ← cloned repos (gitignored)
├── chroma_db/                      ← persistence (gitignored)
└── eval/results/                   ← ragas reports (committed)
```

## AST chunk spec (the differentiator)

Each chunk row in Chroma:

```python
{
  "text": <source segment>,
  "metadata": {
    "file_path": "src/foo/bar.py",
    "start_line": 42, "end_line": 78,
    "node_type": "function" | "method" | "class" | "module_header",
    "qualified_name": "foo.bar.MyClass.do_thing",
    "signature": "def do_thing(self, x: int) -> str",
    "docstring": "...",
    "decorators": ["@cached"],
    "parent_class": "MyClass" | None,
    "imports_used": ["os", "typing.Optional"],
    "calls": ["helper", "self._cache"],
    "header_ref": "<id of module_header chunk>",
    "loc": 36,
    "part": "1/1",  ← split marker for long functions
    "git_last_modified": "2024-11-12",
    "repo_id": "owner/name@sha"
  }
}
```

**Rules:**
- One synthetic `module_header` chunk per file (imports + module-level constants), referenced by `header_ref` on every function/class chunk in the file. Solves "imports aren't inside any function" without duplicating tokens.
- Long functions split on logical boundaries (inner blocks, comment headers), capped at ~1500 tokens. All sibling parts hydrated together at retrieval time.
- Fallback to line-window chunking only when `ast.parse` fails (e.g., Python 2 or syntax errors).

## CRAG graph (3 nodes, hard cap)

```
START → retrieve → grade → ┬─ relevant ──→ generate → END
                           ├─ ambiguous ─→ rewrite_query → retrieve  (retries++, max 2)
                           └─ irrelevant → web_fallback → generate → END
```

- Grader returns enum `{relevant, ambiguous, irrelevant}` via OpenAI structured output (not a free-form score).
- `retries` counter in state; hard-cap at 2 to prevent loops.
- Tavily allowlist: `docs.python.org`, common library docs (`fastapi.tiangolo.com`, `requests.readthedocs.io`, etc.) — config-driven.
- Calibrate grader on 10 hand-built adversarial queries before declaring it works.

## Eval strategy (built in **Phase 2**, not the end)

**Target repo:** `psf/requests` (small, well-documented, recognizable).

**Dataset (~55 Q/A):**
1. **40 synthetic** — for each public function, feed `(signature, docstring)` to gpt-4o, ask: *"Generate a question whose answer is this function."* `expected_files` = source file.
2. **15 hand-written multi-hop** — "how does Session interact with adapters?" — these are what separate good RAG from great RAG.
3. (Optional v1.1) Mine closed PRs for "how do I..." questions in linked issues.

**Metrics reported (Ragas):**
- `faithfulness`, `answer_relevancy`, `context_precision`, `context_recall`

**The README table** (the most important deliverable):

| System | Faithfulness | Answer Rel. | Ctx Precision | Ctx Recall | p50 latency | Cost / query |
|---|---|---|---|---|---|---|
| Baseline (vanilla RAG) | … | … | … | … | … | $… |
| + AST chunking | … | … | … | … | … | $… |
| + CRAG | … | … | … | … | … | $… |

Numbers, not adjectives. This table is what hiring managers screenshot.

## Build phases (each broken into teachable steps)

Each phase below contains numbered **steps**. We do ONE step at a time: I explain the concept, write the minimal code, you ask questions, we commit, then move on.

### Phase 0 — Scaffold (4 steps)
0.1 Create directory + `git init` + `.gitignore`
0.2 Set up Python venv + `pyproject.toml` (uv) — explain why uv vs pip
0.3 Add `.env.example`, `config.py` — explain 12-factor config
0.4 Add `Makefile`, `ruff`, `pytest` skeleton — explain dev tooling discipline
**→ Commit + push to GitHub (create empty repo first).**

### Phase 1 — Ingestion (5 steps) — the differentiator
1.1 `repo_loader.py` — clone a repo with gitpython
1.2 Walk Python files; intro to Python's `ast` module (live demo on a small file)
1.3 `python_ast.py` — extract function/class chunks w/ basic metadata
1.4 Add the full metadata spec (qualified_name, imports_used, calls, header_ref)
1.5 Long-function splitting + fallback chunker
**→ Commit after each step. Push at end of phase.**

### Phase 2 — Storage + Retrieval + **Eval harness first** (6 steps)
2.1 `bge.py` — sentence-transformers embedder, explain what embeddings *are*
2.2 `chroma_store.py` — persistent collection per repo
2.3 `retriever.py` — top-k vector search + sibling-part hydration
2.4 `build_dataset.py` — synthetic Q/A from docstrings on `psf/requests`
2.5 `ragas_runner.py` — Ragas metrics, explain what each one measures
2.6 **Run baseline eval, record numbers in `eval/results/`**
**→ Commit. Push. This is the "eval-first" milestone — already a portfolio-grade artifact.**

### Phase 3 — Naive LangGraph agent (4 steps)
3.1 `state.py` — TypedDict, explain LangGraph state model
3.2 `nodes/retrieve.py` + `nodes/generate.py` — minimal 2-node graph
3.3 `graph.py` — wire nodes, compile
3.4 **Re-run eval, record agent numbers vs baseline.**
**→ Commit. Push.**

### Phase 4 — CRAG self-correction (4 steps)
4.1 `nodes/grade.py` — structured-output grader, calibrate on 10 adversarial queries
4.2 `nodes/rewrite.py` — query rewriting node
4.3 `nodes/web_fallback.py` — Tavily w/ docs allowlist
4.4 **Re-run eval, fill in the README before/after table.**
**→ Commit. Push. This is the senior-signal milestone.**

### Phase 5 — API + UI (5 steps)
5.1 `api/main.py` + `/ingest` route
5.2 `/query` route w/ streaming
5.3 `streamlit_app.py` — chat UI
5.4 **Live CRAG trace panel** (shows grade, retries, path taken)
5.5 Citations panel w/ clickable file links
**→ Commit. Push.**

### Phase 6 — Production polish (4 steps)
6.1 Dockerfile + docker-compose
6.2 Cost / latency instrumentation
6.3 README w/ eval table, Mermaid diagram, Limitations, Roadmap
6.4 Record Loom demo, link in README top
**→ Commit. Push. Tag `v1.0.0`.**

### Phase 7 — Deploy + visibility (3 steps)
7.1 Deploy to HuggingFace Spaces
7.2 Write LinkedIn post w/ eval table screenshot + Loom + repo link
7.3 Add to resume / GitHub pinned repos
**→ Done.**

**v1 explicitly NOT shipping:** run_code tool (stubbed), multi-language (Python only), authentication, multi-user state.

## Critical files

- `src/codesage/ingestion/chunkers/python_ast.py` — chunker w/ metadata spec
- `src/codesage/agent/graph.py` — LangGraph wiring
- `src/codesage/agent/nodes/grade.py` — CRAG grader (structured output)
- `src/codesage/eval/runners/ragas_runner.py` — eval harness
- `src/codesage/ui/streamlit_app.py` — chat + CRAG trace panel
- `README.md` — eval table is the project

## Top 3 risks (and mitigations)

1. **Eval is the project.** If we ship without before/after Ragas numbers, the rest is decoration. → Build eval harness in Phase 2, not Phase 5; baseline numbers exist before agent code is written.
2. **CRAG gimmickry.** If self-correction isn't *visible*, reviewers can't tell it from vanilla RAG. → Streamlit trace panel showing grade outcome + retry count + which path executed.
3. **Scope creep via run-code / multi-lang.** Lowest-ROI features. → Stub run-code, defer tree-sitter; document them in README "Roadmap" so the design intent is clear.

## Verification (end-to-end)

After Phase 6:

```bash
# 1. Ingest the target repo
make ingest REPO=https://github.com/psf/requests

# 2. Run eval (baseline vs CRAG)
make eval

# 3. Inspect report
open eval/results/requests_baseline_vs_crag.md

# 4. Smoke test API
make run-api &
curl -X POST localhost:8000/query \
  -d '{"repo":"psf/requests","question":"How does Session retry?"}'

# 5. Smoke test UI
make run-ui  # streamlit at :8501, ask 3 questions, watch CRAG trace panel
```

After Phase 7:
- Public HF Spaces URL loads, ingest of a small repo works, two example questions return cited answers, CRAG trace visible.

## What this lands in interviews

- "AST-aware chunking with import-aware metadata" — concrete, defensible.
- "CRAG with structured-output grading capped at 2 retries" — shows you read the paper.
- "Ragas eval table with baseline vs final" — you measure, you don't guess.
- "Stubbed run_code behind a flag with e2b roadmap" — shows judgment about what *not* to ship.
