from __future__ import annotations
import pandas as pd
from ..data.tables import read_labeled_mutations
from .model import train_supervised, save_bundle


def build_train_frame(engine, train_df: pd.DataFrame, holdout_ids) -> tuple:
    """Training features with DMS values of holdout ids blanked (leakage guard)."""
    overlap = set(train_df["mutation"]) & set(holdout_ids)
    if overlap:
        raise AssertionError(f"LEAKAGE: {len(overlap)} train ids are in holdout: {sorted(overlap)[:5]}")
    fb = engine.make_builder(mask_ids=holdout_ids)
    X = fb.featurize(train_df["mutation"].tolist())
    keep = X["in_window"].values
    return X[keep], train_df["label"].values[keep]


def train_and_save(engine, seed: int, save: bool = True) -> dict:
    cfg = engine.cfg
    train_df = read_labeled_mutations(engine.path(cfg["processed"]["train"]))
    hold_df = read_labeled_mutations(engine.path(cfg["processed"]["holdout"]))
    X, y = build_train_frame(engine, train_df, hold_df["mutation"])
    bundle = train_supervised(X, y, cfg["model"]["supervised_features"], seed, cfg["model"]["cv_folds"])
    if save:
        save_bundle(bundle, engine.path(cfg["model"]["bundle_path"]))
    return bundle
