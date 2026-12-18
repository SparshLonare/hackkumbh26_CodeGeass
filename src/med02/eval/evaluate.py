"""Holdout evaluation: baselines + ablations + supervised, mean/std over seeds."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from ..data.tables import read_labeled_mutations
from ..escape.model import predict_supervised
from ..escape.training import train_and_save
from ..utils.seed import set_seed
from .metrics import auprc, auroc, recall_at_k


def _metrics(y, s, ks):
    out = {"auroc": auroc(y, s), "auprc": auprc(y, s)}
    for k in ks:
        out[f"recall@{k}"] = recall_at_k(y, s, k)
    return out


def method_scores(engine, feats: pd.DataFrame, seed: int, bundle=None) -> dict:
    u = engine.unsup
    rng = np.random.default_rng(seed)
    m = {
        "random": rng.random(len(feats)),
        "esm_llr_only": feats["esm_llr"].fillna(feats["esm_llr"].min()).values,
        "evescape_full": u.score(feats).values,
        "ablate_no_fitness": u.score(feats, drop=["fitness"]).values,
        "ablate_no_access": u.score(feats, drop=["access"]).values,
        "ablate_no_dissim": u.score(feats, drop=["dissim"]).values,
        "ablate_no_dms_in_fitness": u.score(feats, use_dms=False).values,
    }
    if bundle is not None:
        m["supervised"] = predict_supervised(bundle, feats)
    return m


def run_evaluation(engine, seeds, ks, retrain: bool = True) -> dict:
    cfg = engine.cfg
    hold = read_labeled_mutations(engine.path(cfg["processed"]["holdout"]))
    fb = engine.make_builder()  # eval-time features: unmasked pre-cutoff DMS values
    feats = fb.featurize(hold["mutation"].tolist())
    keep = feats["in_window"].values
    hold, feats = hold[keep].reset_index(drop=True), feats[keep]
    y = hold["label"].values
    if len(set(y)) < 2:
        raise ValueError("Holdout has a single class; AUROC undefined.")
    subsets = {"all": np.ones(len(y), bool)}
    if "recurrent" in hold.columns:
        # When the source VOC table is available, apply SPLIT.md's strict
        # novelty definition. recurrent=False alone is insufficient: some
        # BA.1 positives were first observed before the cutoff and are not
        # novel. Keep the older recurrent-only behavior for synthetic test
        # workspaces that do not provide the VOC provenance table.
        voc_rel = cfg.get("processed", {}).get("voc_table")
        voc_path = engine.path(voc_rel) if voc_rel else None
        if voc_path is not None and Path(voc_path).is_file():
            voc = pd.read_csv(voc_path)

            def as_bool(series):
                return series.astype(str).str.lower().isin(["1", "true", "yes"])

            rbd = as_bool(voc["in_rbd"])
            in_evescape = as_bool(voc["in_evescape"])
            defining = as_bool(voc["is_defining"])
            old = {"Alpha", "Beta", "Gamma", "Delta"}
            old_defining = set(voc.loc[rbd & voc.variant.isin(old) & defining, "mutation"])
            cutoff_month = str(cfg.get("temporal_split", {}).get("cutoff_date", "2021-11-01"))[:7]
            omicron = voc.loc[
                rbd & in_evescape & voc.variant.eq("Omicron BA.1") &
                (voc.first_observed_month.astype(str) >= cutoff_month)
            ]
            novel_ids = set(omicron.mutation) - old_defining
            novel_positive = (y == 1) & hold.mutation.isin(novel_ids).to_numpy()
            if novel_positive.any():
                subsets["novel_only"] = (y == 0) | novel_positive
            else:
                # Do not publish a misleading novel-only AUROC when the
                # strict split contains no qualifying novel positive.
                no_novel_warning = "strict novel-only metrics skipped: no qualifying novel positives in holdout"
        else:
            rec = hold["recurrent"].astype(str).str.lower().isin(["1", "true", "yes"]).values
            subsets["novel_only"] = ~((y == 1) & rec)
    results = {"n_holdout": int(len(y)), "n_pos": int(y.sum()), "seeds": list(seeds), "subsets": {}}
    if "no_novel_warning" in locals():
        results["warnings"] = [no_novel_warning]
    per_seed = {name: {} for name in subsets}
    for seed in seeds:
        set_seed(seed)
        bundle = None
        if retrain:
            try:
                bundle = train_and_save(engine, seed, save=False)
            except Exception as e:  # noqa: BLE001
                results.setdefault("warnings", []).append(f"supervised skipped (seed {seed}): {e}")
        scores = method_scores(engine, feats, seed, bundle)
        for name, mask in subsets.items():
            for meth, s in scores.items():
                per_seed[name].setdefault(meth, []).append(_metrics(y[mask], np.asarray(s)[mask], ks))
    for name, d in per_seed.items():
        results["subsets"][name] = {}
        for meth, lst in d.items():
            keys = lst[0].keys()
            results["subsets"][name][meth] = {k: {"mean": float(np.mean([r[k] for r in lst])),
                                                  "std": float(np.std([r[k] for r in lst]))} for k in keys}
    results["backend"] = engine.backend
    return results


def print_table(results: dict) -> None:
    for name, d in results["subsets"].items():
        print(f"\n=== subset: {name} (holdout n={results['n_holdout']}, positives={results['n_pos']}) ===")
        print(f"{'method':28s} {'AUROC':>14s} {'AUPRC':>14s}")
        for meth, m in d.items():
            a, p = m["auroc"], m["auprc"]
            print(f"{meth:28s} {a['mean']:.3f}+/-{a['std']:.3f}  {p['mean']:.3f}+/-{p['std']:.3f}")


def save_results(results: dict, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(results, indent=2))
