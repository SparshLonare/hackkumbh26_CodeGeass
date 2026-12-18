from __future__ import annotations
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[3]


def load_backend_config(path: str | None = None, root: str | Path | None = None) -> dict:
    root = Path(root) if root else ROOT
    p = Path(path) if path else root / "configs" / "backend.yaml"
    with open(p) as f:
        cfg = yaml.safe_load(f)
    cfg["_root"] = str(root)
    return cfg


def resolve(cfg: dict, rel: str) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else Path(cfg["_root"]) / p
