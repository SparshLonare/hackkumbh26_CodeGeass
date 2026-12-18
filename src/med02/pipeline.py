"""Thin wrapper kept for compatibility: run_pipeline(fasta_text) -> results dict."""
from __future__ import annotations
from .engine import Engine
from .utils.backend_config import load_backend_config

_ENGINE = None


def get_engine() -> Engine:
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = Engine(load_backend_config())
    return _ENGINE


def set_engine(engine: Engine) -> None:
    global _ENGINE
    _ENGINE = engine


def run_pipeline(fasta_text: str) -> dict:
    return get_engine().analyze(fasta_text)
