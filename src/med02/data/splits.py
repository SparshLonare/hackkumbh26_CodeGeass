"""Build mutation-level, date-aware train and evaluation splits."""
from __future__ import annotations

from typing import Iterable

import pandas as pd


def assert_no_overlap(train_ids: Iterable[str], holdout_ids: Iterable[str]) -> None:
    """Raise when a mutation identifier occurs in both datasets."""
    overlap = set(map(str, train_ids)) & set(map(str, holdout_ids))
    if overlap:
        raise AssertionError(f"LEAKAGE: {len(overlap)} ids in both train and holdout: {sorted(overlap)[:5]}")


def mutation_id(frame: pd.DataFrame) -> pd.Series:
    """Return canonical single amino-acid mutation IDs from pos/ref/alt or mutation."""
    if "mutation_id" in frame:
        return frame["mutation_id"].astype(str)
    if "mutation" in frame:
        return frame["mutation"].astype(str)
    required = {"pos", "ref", "alt"}
    if not required.issubset(frame.columns):
        raise ValueError("Input requires mutation_id, mutation, or pos/ref/alt columns")
    return frame.ref.astype(str).str.upper() + frame.pos.astype(int).astype(str) + frame.alt.astype(str).str.upper()


def build_temporal_split(dms: pd.DataFrame, vocs: pd.DataFrame, cutoff: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Make pre-cutoff DMS training rows and a mutation-disjoint VOC/DMS holdout.

    DMS rows require mutation identifiers, measurement_date, and escape_label.
    VOC rows require mutation identifiers and may provide label/variant. Any
    post-cutoff VOC mutation becomes a positive; DMS rows for those IDs are
    assigned to holdout regardless of assay date to prevent mutation leakage.
    Remaining post-cutoff DMS escape measurements are evaluation examples.
    """
    dms = dms.copy()
    vocs = vocs.copy()
    dms["mutation_id"] = mutation_id(dms)
    vocs["mutation_id"] = mutation_id(vocs)
    if not {"measurement_date", "escape_label"}.issubset(dms.columns):
        raise ValueError("DMS input needs measurement_date and escape_label columns")
    voc_date = next((c for c in ("date", "first_detected", "first_detection_date", "collection_date") if c in vocs), None)
    if voc_date:
        vocs = vocs[pd.to_datetime(vocs[voc_date], errors="raise") >= pd.Timestamp(cutoff)]
    if "label" in vocs:
        vocs = vocs[vocs.label.astype(str).str.lower().isin({"1", "true", "positive", "voc"})]
    dms["measurement_date"] = pd.to_datetime(dms.measurement_date, errors="raise")
    boundary = pd.Timestamp(cutoff)
    voc_ids = set(vocs.mutation_id)
    dms["label"] = pd.to_numeric(dms.escape_label, errors="raise").astype(int)
    if not dms.label.isin([0, 1]).all():
        raise ValueError("escape_label must contain binary 0/1 values")
    eval_dms = dms[dms.measurement_date >= boundary].copy()
    eval_ids = voc_ids | set(eval_dms.mutation_id)
    train = dms[(dms.measurement_date < boundary) & ~dms.mutation_id.isin(eval_ids)].copy()
    train["split"] = "train"

    # Later VOCs are positive, and their pre-cutoff DMS rows are excluded above.
    positive = vocs.drop_duplicates("mutation_id").copy()
    positive["label"] = 1
    positive["source"] = "post_cutoff_voc"

    # Explicit post-cutoff DMS rows evaluate the designated escape labels.
    eval_dms["source"] = "post_cutoff_dms"
    eval_dms = eval_dms[~eval_dms.mutation_id.isin(voc_ids)]
    holdout = pd.concat([positive, eval_dms], ignore_index=True, sort=False)
    holdout = holdout.drop_duplicates("mutation_id", keep="first")
    holdout["split"] = "holdout"
    assert_no_overlap(train.mutation_id, holdout.mutation_id)
    return train.reset_index(drop=True), holdout.reset_index(drop=True)
