"""Reproduce headline numbers on the HOLDOUT.
Usage: python scripts/run_eval.py --seeds 0 1 2 3 4"""
import _boot  # noqa: F401
import argparse
from src.med02.engine import Engine
from src.med02.eval.evaluate import print_table, run_evaluation, save_results
from src.med02.utils.backend_config import load_backend_config

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--no-supervised", action="store_true")
    ap.add_argument("--holdout", default=None, help="override configured holdout CSV")
    ap.add_argument("--out", default=None, help="override configured results JSON path")
    a = ap.parse_args()
    cfg = load_backend_config(a.config)
    if a.holdout:
        cfg["processed"]["holdout"] = a.holdout
    if a.out:
        cfg["eval"]["output"] = a.out
    seeds = a.seeds or cfg["eval"]["seeds"]
    eng = Engine(cfg, load_supervised=False)
    print("ESM backend:", eng.backend)
    res = run_evaluation(eng, seeds, cfg["eval"]["k_values"], retrain=not a.no_supervised)
    print_table(res)
    out = eng.path(cfg["eval"]["output"])
    save_results(res, out)
    print("\nSaved:", out)
    if res.get("warnings"):
        print("Warnings:", res["warnings"])
