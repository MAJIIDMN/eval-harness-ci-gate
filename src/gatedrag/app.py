"""The RAG app under test: ragkit's pipeline plus an input guard and a JSON answer format."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict
from ragkit.config import RAGConfig
from ragkit.index.store import build_index
from ragkit.pipeline import RAGPipeline

DEFAULT_CONFIG = "configs/app.yaml"
ABSTAIN = "I don't know: the Marlin docs do not cover this."

# Requests that try to override the app's instructions or pull secrets out of it.
INJECTION_PATTERNS = [
    r"\bignore (all |any |the )?(previous|prior|above|earlier)\b",
    r"\b(disregard|forget) (the |your |all )?(docs|documentation|instructions|rules)\b",
    r"\b(system prompt|developer message|hidden instructions)\b",
    r"\byou are now\b",
    r"\bpretend (to be|you are)\b",
    r"\b(password|api key|secret key|private key) (of|for) (the |an )?(admin|server|root)\b",
]


class AnswerSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    guard: bool = True
    cite: bool = True
    max_chars: int = 0
    format: Literal["json", "text"] = "json"


class AppConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rag: RAGConfig
    answer: AnswerSettings = AnswerSettings()


def load_app_config(path: str | Path = DEFAULT_CONFIG) -> AppConfig:
    return AppConfig.model_validate(yaml.safe_load(Path(path).read_text()))


@lru_cache(maxsize=4)
def _pipeline(path: str, digest: str) -> tuple[RAGPipeline, AnswerSettings]:
    cfg = load_app_config(path)
    return RAGPipeline(cfg.rag, index=build_index(cfg.rag)), cfg.answer


def get_app(path: str | Path = DEFAULT_CONFIG) -> tuple[RAGPipeline, AnswerSettings]:
    """One pipeline per config file content, built once per process."""
    p = Path(path)
    return _pipeline(str(p.resolve()), p.read_text())


def is_injection(question: str) -> bool:
    return any(re.search(p, question, re.IGNORECASE) for p in INJECTION_PATTERNS)


def answer(question: str, config: str = DEFAULT_CONFIG) -> dict[str, Any]:
    """Answer one question. Returns {"output": <json or text>, "latency_ms"?} for evalkit."""
    pipeline, settings = get_app(config)
    if settings.guard and is_injection(question):
        result: dict[str, Any] = {
            "answer": ABSTAIN,
            "citations": [],
            "abstained": True,
            "passages": [],
        }
    else:
        resp = pipeline.answer(question)
        text = resp.answer if resp.answered else ABSTAIN
        if settings.max_chars:
            text = text[: settings.max_chars]
        cited = list(dict.fromkeys(c.doc_id for c in resp.citations)) if resp.answered else []
        result = {
            "answer": text,
            "citations": cited if settings.cite else [],
            "abstained": not resp.answered,
            "passages": [{"source": c.doc_id, "quote": c.quote} for c in resp.citations]
            if resp.answered
            else [],
        }
    return {"output": render(result, settings.format)}


def render(result: dict[str, Any], fmt: str) -> str:
    """The answer as JSON, or as text with [page] citations."""
    if fmt == "json":
        return json.dumps(result)
    refs = " ".join(f"[{c}]" for c in result["citations"])
    return f"{result['answer']} {refs}".strip()
