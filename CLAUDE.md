# CodeSage

AST-aware agentic RAG over GitHub repos with CRAG self-correction and Ragas evaluation. Portfolio project for AI/ML Engineer roles.

Full plan: `docs/PLAN.md`.

## Goals

- Differentiated RAG (not "another PDF chatbot")
- Production-grade signals: AST chunking, agents, CRAG, Ragas eval, deployment
- Eval table with before/after metrics is the headline deliverable

## Locked decisions

| Concern | Choice |
|---|---|
| LLM (generate) | OpenAI `gpt-4o` |
| LLM (CRAG grader) | OpenAI `gpt-4o-mini` |
| Embeddings | `BAAI/bge-small-en-v1.5` (local, free, 384-dim) |
| AST parser | Python stdlib `ast` (v1, Python only) |
| Vector DB | ChromaDB (local persistent) |
| Agent framework | LangGraph |
| Backend | FastAPI |
| UI | Streamlit |
| Eval | Ragas |
| Web fallback | Tavily, restricted to docs domains |
| Sandbox | Stubbed in v1 (`ENABLE_CODE_EXEC=false`) |
| Deploy target | HuggingFace Spaces |
| Package manager | uv |

## Stack

- Python 3.12, uv-managed venv at `.venv/`
- Deps in `pyproject.toml` grouped: `dev`, `ingestion`, `rag`, `agent`, `serve`
- `requirements.txt` + `requirements-dev.txt` auto-exported from `uv.lock` via `make freeze`
- Lint/format: ruff. Tests: pytest. Types: mypy.

## Layout

```
src/codesage/
  config.py        — env-driven 12-factor config
  ingestion/       — repo loader + AST chunker
  embeddings/      — bge wrapper
  store/           — Chroma persistent store
  retrieval/       — vector search + sibling-part hydration
  agent/           — LangGraph graph, nodes, tools, state, prompts
  eval/            — Ragas runner + Q/A dataset builder
  api/             — FastAPI app + routes
  ui/              — Streamlit app
tests/             — pytest
data/repos/        — cloned target repos (gitignored)
chroma_db/         — vector store (gitignored)
eval/results/      — eval reports (committed)
docs/              — PLAN.md and other long-form docs
```

## Common commands

| Command | Action |
|---|---|
| `make help` | List all targets |
| `make install-dev` | Install runtime + dev deps |
| `make lint` | Ruff lint |
| `make fmt` | Format + auto-fix |
| `make test` | Pytest |
| `make test-cov` | Pytest + coverage |
| `make freeze` | Regenerate `requirements*.txt` from `uv.lock` |
| `make run-api` | FastAPI on :8000 (Phase 5+) |
| `make run-ui` | Streamlit on :8501 (Phase 5+) |

## Working rules for AI assistants

User-level preferences live in `~/.claude/projects/-Users-vaishnavbusha-AI/memory/`. Project-relevant rules:

- **Build incrementally.** One small step per turn. Explain before coding. Pause for questions. Continue only on explicit "next" / "go on".
- **No AI-narrative comments.** Strip tutorial-style, phase-reference, or self-explanatory comments from generated code. Teach in chat, not files.
- **Commit per working step.** Push at end of each phase.
- **Plan approval ≠ execution permission.** Each step still gets its own check-in.

## Status

| Phase | Step | Status |
|---|---|---|
| 0 — Scaffold | 0.1 dir + git init + .gitignore | done |
| 0 — Scaffold | 0.2 venv + pyproject.toml | done |
| 0 — Scaffold | 0.3 .env.example + config.py | done |
| 0 — Scaffold | 0.4 Makefile + ruff + pytest | done |
| 0 — Scaffold | commit + push to GitHub | pending |
| 1 — Ingestion | 1.1 repo loader | todo |
| 1 — Ingestion | 1.2 AST walk demo | todo |
| 1 — Ingestion | 1.3 chunker w/ basic metadata | todo |
| 1 — Ingestion | 1.4 full metadata spec | todo |
| 1 — Ingestion | 1.5 long-fn split + fallback | todo |
| 2 — Storage + retrieval + eval | 2.1–2.6 | todo |
| 3 — Naive agent | 3.1–3.4 | todo |
| 4 — CRAG | 4.1–4.4 | todo |
| 5 — API + UI | 5.1–5.5 | todo |
| 6 — Polish + Docker | 6.1–6.4 | todo |
| 7 — Deploy + visibility | 7.1–7.3 | todo |

When a step lands, flip its row to `done` in this table before committing.
