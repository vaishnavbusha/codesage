from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _path(env_var: str, default: str) -> Path:
    raw = os.environ.get(env_var, default)
    p = Path(raw)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    return p.resolve()


OPENAI_API_KEY: str | None = os.environ.get("OPENAI_API_KEY")
OPENAI_MODEL_GENERATE: str = os.environ.get("OPENAI_MODEL_GENERATE", "gpt-4o")
OPENAI_MODEL_GRADE: str = os.environ.get("OPENAI_MODEL_GRADE", "gpt-4o-mini")

EMBEDDING_MODEL: str = os.environ.get("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")

TAVILY_API_KEY: str | None = os.environ.get("TAVILY_API_KEY") or None

DATA_DIR: Path = _path("DATA_DIR", "./data")
REPOS_DIR: Path = _path("REPOS_DIR", "./data/repos")
CHROMA_DIR: Path = _path("CHROMA_DIR", "./chroma_db")
EVAL_RESULTS_DIR: Path = _path("EVAL_RESULTS_DIR", "./eval/results")

ENABLE_CODE_EXEC: bool = _bool(os.environ.get("ENABLE_CODE_EXEC"), default=False)
LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO").upper()


def require_openai_key() -> str:
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not set.")
    return OPENAI_API_KEY


def summary() -> dict[str, object]:
    return {
        "project_root": str(PROJECT_ROOT),
        "openai_key_set": bool(OPENAI_API_KEY),
        "model_generate": OPENAI_MODEL_GENERATE,
        "model_grade": OPENAI_MODEL_GRADE,
        "embedding_model": EMBEDDING_MODEL,
        "tavily_key_set": bool(TAVILY_API_KEY),
        "data_dir": str(DATA_DIR),
        "chroma_dir": str(CHROMA_DIR),
        "enable_code_exec": ENABLE_CODE_EXEC,
        "log_level": LOG_LEVEL,
    }
