"""Train the supervised escape layer on TRAIN only and save models/escape_model.joblib.
Usage: python scripts/train_escape.py --seed 42"""
import _boot  # noqa: F401
import argparse
from src.med02.engine import Engine
from src.med02.escape.training import train_and_save
from src.med02.utils.backend_config import load_backend_config
from src.med02.utils.seed import set_seed

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--config", default=None)
    a = ap.parse_args()
    set_seed(a.seed)
    eng = Engine(load_backend_config(a.config), load_supervised=False)
    print("ESM backend:", eng.backend)
    b = train_and_save(eng, a.seed, save=True)
    print("Chosen model:", b["name"], "| features:", b["features"])
    print("CV AUROC (train only):", b["cv_auroc"])
    print("Saved to", eng.path(eng.cfg["model"]["bundle_path"]))
