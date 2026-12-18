"""Conserved, low-escape vulnerability sites (candidate durable vaccine/drug targets).

vulnerability = w_i*z(intolerance) - w_e*z(site_escape) + w_a*z(access) + w_c*z(conservation)
 - intolerance  = -mean ESM LLR across substitutions (mutations are poorly tolerated)
 - site_escape  = mean unsupervised escape percentile across substitutions (viable AND escaping)
 - access       = structural accessibility (optional)
 - conservation = fraction of aligned sarbecovirus sequences matching the reference (optional)
All computed at run time; nothing hardcoded.
"""
from __future__ import annotations
from typing import Optional
import numpy as np
import pandas as pd


def conservation_from_msa(msa_path, window_start: int, window_len: int) -> Optional[pd.Series]:
    """First record = reference (gapped). Returns Series indexed by spike position."""
    from Bio import SeqIO
    recs = [str(r.seq).upper() for r in SeqIO.parse(str(msa_path), "fasta")]
    if len(recs) < 2:
        return None
    ref = recs[0]
    cols, pos = [], window_start - 1
    for i, ch in enumerate(ref):
        if ch == "-":
            continue
        pos += 1
        cols.append((pos, i))
    out = {}
    for pos, i in cols:
        same = sum(1 for r in recs[1:] if i < len(r) and r[i] == ref[i])
        out[pos] = same / (len(recs) - 1)
    s = pd.Series(out)
    return s[(s.index >= window_start) & (s.index < window_start + window_len)]


def _z(s: pd.Series) -> pd.Series:
    sd = s.std()
    return (s - s.mean()) / (sd if sd and sd > 0 else 1.0)


def rank_sites(universe: pd.DataFrame, scores_pct: pd.Series, access: Optional[pd.Series],
               conservation: Optional[pd.Series], weights: dict, top_n: int = 15) -> pd.DataFrame:
    pos = universe.index.to_series().str.extract(r"(\d+)")[0].astype(int)
    df = pd.DataFrame({"pos": pos.values, "llr": universe["esm_llr"].values,
                       "esc": scores_pct.values}, index=universe.index)
    g = df.groupby("pos")
    site = pd.DataFrame({"intolerance": -g["llr"].mean(), "site_escape": g["esc"].mean()})
    site["access"] = access.reindex(site.index) if access is not None else np.nan
    site["conservation"] = conservation.reindex(site.index) if conservation is not None else np.nan
    v = weights["intolerance"] * _z(site["intolerance"]) - weights["escape"] * _z(site["site_escape"])
    if site["access"].notna().any():
        v = v + weights["access"] * _z(site["access"]).fillna(0)
    if site["conservation"].notna().any():
        v = v + weights["conservation"] * _z(site["conservation"]).fillna(0)
    site["vulnerability"] = v
    site = site.sort_values("vulnerability", ascending=False)
    site.index.name = "pos"
    return site.head(top_n).reset_index()
