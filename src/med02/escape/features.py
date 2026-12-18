"""Per-mutation features for an RBD window.

Columns: esm_llr, dms_bind, dms_expr, site_access, blosum, d_hydro, d_vol, in_window.
LEAKAGE CONTROL: `mask_ids` blanks the DMS values of those mutations (use the holdout ids when
building TRAINING features). DMS binding/expression tables must contain only pre-cutoff measurements.
"""
from __future__ import annotations
from typing import Dict, Iterable, Optional
import numpy as np
import pandas as pd
from .esm_scoring import AA, AA_IDX
from .aa_properties import blosum, d_hydro, d_vol
from ..data.tables import parse_mutation

FEATURE_COLS = ["esm_llr", "dms_bind", "dms_expr", "site_access", "blosum", "d_hydro", "d_vol"]


class FeatureBuilder:
    def __init__(self, window_seq: str, window_start: int, llr: np.ndarray,
                 dms_bind: Optional[pd.Series] = None, dms_expr: Optional[pd.Series] = None,
                 site_access: Optional[pd.Series] = None, mask_ids: Iterable[str] = ()):
        self.seq = window_seq
        self.start = window_start
        self.llr = llr
        self.dms_bind = dms_bind
        self.dms_expr = dms_expr
        self.site_access = site_access
        self.mask = set(mask_ids)

    def universe_ids(self):
        ids = []
        for i, w in enumerate(self.seq):
            if w not in AA_IDX:
                continue
            for a in AA:
                if a != w:
                    ids.append(f"{w}{self.start + i}{a}")
        return ids

    def universe(self) -> pd.DataFrame:
        return self.featurize(self.universe_ids())

    def _lookup(self, series: Optional[pd.Series], mid: str):
        if series is None or mid in self.mask:
            return np.nan
        return float(series.get(mid, np.nan))

    def featurize(self, ids) -> pd.DataFrame:
        rows = []
        for mid in ids:
            row = {c: np.nan for c in FEATURE_COLS}
            row["in_window"] = False
            try:
                ref, pos, alt = parse_mutation(mid)
            except ValueError:
                rows.append(row)
                continue
            i = pos - self.start
            if 0 <= i < len(self.seq) and self.seq[i] == ref and alt in AA_IDX and ref in AA_IDX:
                row["in_window"] = True
                row["esm_llr"] = float(self.llr[i, AA_IDX[alt]])
                row["dms_bind"] = self._lookup(self.dms_bind, mid)
                row["dms_expr"] = self._lookup(self.dms_expr, mid)
                row["site_access"] = (float(self.site_access.get(pos, np.nan))
                                      if self.site_access is not None else np.nan)
                row["blosum"] = blosum(ref, alt)
                row["d_hydro"] = d_hydro(ref, alt)
                row["d_vol"] = d_vol(ref, alt)
            rows.append(row)
        return pd.DataFrame(rows, index=list(ids))


def compute_stats(universe: pd.DataFrame, min_count: int = 10) -> Dict[str, tuple]:
    """Label-free (mean, std) per feature over ALL possible single mutants (no leakage)."""
    stats = {}
    for c in FEATURE_COLS:
        s = universe[c].dropna()
        if len(s) >= min_count:
            sd = float(s.std()) or 1.0
            stats[c] = (float(s.mean()), sd)
    return stats
