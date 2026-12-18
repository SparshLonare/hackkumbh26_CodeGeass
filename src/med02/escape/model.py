"""Escape models.

1) UnsupervisedEscape: EVEscape-style  score = sum_c log sigmoid(z_c)  over components
   fitness (ESM LLR + DMS binding/expression), access (structural accessibility), dissim
   (BLOSUM / hydropathy / volume change). Needs NO labels -> no leakage by construction.
2) Supervised layer: LogisticRegression vs RandomForest chosen by seeded CV on TRAIN only,
   then refit on all train. Never sees the holdout.
"""
from __future__ import annotations
from pathlib import Path
from typing import Dict, Iterable, Optional
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

COMPONENTS = ("fitness", "access", "dissim")


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


class UnsupervisedEscape:
    def __init__(self, stats: Dict[str, tuple]):
        self.stats = stats

    def _z(self, s: pd.Series, col: str, sign: float = 1.0) -> pd.Series:
        m, sd = self.stats[col]
        return sign * (s - m) / sd

    def components(self, f: pd.DataFrame, use_dms: bool = True) -> pd.DataFrame:
        out = pd.DataFrame(index=f.index)
        parts = []
        if "esm_llr" in self.stats:
            parts.append(self._z(f["esm_llr"], "esm_llr"))
        if use_dms:
            for c in ("dms_bind", "dms_expr"):
                if c in self.stats:
                    parts.append(self._z(f[c], c))
        out["fitness"] = pd.concat(parts, axis=1).mean(axis=1, skipna=True) if parts else np.nan
        out["access"] = self._z(f["site_access"], "site_access") if "site_access" in self.stats else np.nan
        dparts = []
        if "blosum" in self.stats:
            dparts.append(self._z(f["blosum"], "blosum", -1.0))
        for c in ("d_hydro", "d_vol"):
            if c in self.stats:
                dparts.append(self._z(f[c], c))
        out["dissim"] = pd.concat(dparts, axis=1).mean(axis=1) if dparts else np.nan
        return out

    def score(self, f: pd.DataFrame, drop: Iterable[str] = (), use_dms: bool = True) -> pd.Series:
        comps = self.components(f, use_dms=use_dms)
        total = pd.Series(0.0, index=f.index)
        for c in COMPONENTS:
            if c in drop:
                continue
            p = _sigmoid(comps[c].astype(float))
            total = total + np.log(np.clip(p.fillna(1.0), 1e-9, 1.0))
        return total

    def viability(self, f: pd.DataFrame) -> pd.Series:
        return _sigmoid(self.components(f)["fitness"].astype(float).fillna(0.0))


# ---------------- supervised layer ----------------
def _candidates(seed: int):
    return {
        "logreg": LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000, random_state=seed),
        "rf": RandomForestClassifier(n_estimators=300, min_samples_leaf=3, class_weight="balanced_subsample",
                                     random_state=seed, n_jobs=-1),
    }


def train_supervised(X: pd.DataFrame, y: np.ndarray, feature_cols: list, seed: int, cv_folds: int = 5) -> dict:
    """Pick the best candidate by seeded stratified CV AUROC on TRAIN only; refit on all train."""
    y = np.asarray(y).astype(int)
    if len(set(y)) < 2:
        raise ValueError("Training labels contain a single class; cannot train a supervised model.")
    cols = [c for c in feature_cols if c in X.columns and X[c].notna().any()]
    folds = max(2, min(cv_folds, int(np.bincount(y).min())))
    skf = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    cv, best = {}, None
    for name, clf in _candidates(seed).items():
        pipe = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("clf", clf)])
        auc = float(np.mean(cross_val_score(pipe, X[cols], y, cv=skf, scoring="roc_auc")))
        cv[name] = auc
        if best is None or auc > cv[best[0]]:
            best = (name, pipe)
    best[1].fit(X[cols], y)
    return {"model": best[1], "name": best[0], "features": cols, "cv_auroc": cv, "seed": seed}


def predict_supervised(bundle: dict, X: pd.DataFrame) -> np.ndarray:
    return bundle["model"].predict_proba(X[bundle["features"]])[:, 1]


def save_bundle(bundle: dict, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path)


def load_bundle(path) -> Optional[dict]:
    p = Path(path)
    return joblib.load(p) if p.exists() else None
