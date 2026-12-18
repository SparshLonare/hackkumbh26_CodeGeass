from __future__ import annotations
import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score


def auroc(y_true, y_score) -> float:
    return float(roc_auc_score(y_true, y_score))


def auprc(y_true, y_score) -> float:
    return float(average_precision_score(y_true, y_score))


def recall_at_k(y_true, y_score, k: int) -> float:
    y_true = np.asarray(y_true)
    order = np.argsort(-np.asarray(y_score))[:k]
    return float(y_true[order].sum() / max(y_true.sum(), 1))


def random_baseline(y_true, k: int, seeds=(0, 1, 2, 3, 4)) -> dict:
    aucs, recs = [], []
    for s in seeds:
        scores = np.random.default_rng(s).random(len(y_true))
        aucs.append(auroc(y_true, scores))
        recs.append(recall_at_k(y_true, scores, k))
    return {"auroc_mean": float(np.mean(aucs)), "recall_at_k_mean": float(np.mean(recs))}
