"""Flexible readers for the CSV/TSV tables the backend needs.

Mutation ids are always strings like 'N501Y' (ref aa, spike position, alt aa).
A table may give ids in a 'mutation' column OR as separate pos/ref/alt columns.
"""
from __future__ import annotations
import re
from typing import Dict, Optional, Tuple
import numpy as np
import pandas as pd

MUT_RE = re.compile(r"^([A-Za-z])(\d+)([A-Za-z])$")


def parse_mutation(m: str) -> Tuple[str, int, str]:
    mm = MUT_RE.match(str(m).strip())
    if not mm:
        raise ValueError(f"Bad mutation id '{m}' (expected like N501Y)")
    return mm.group(1).upper(), int(mm.group(2)), mm.group(3).upper()


def pick(cols, candidates) -> Optional[str]:
    low = {str(c).lower(): c for c in cols}
    for c in candidates:
        if c in low:
            return low[c]
    return None


def read_any(path) -> pd.DataFrame:
    return pd.read_csv(path, sep=None, engine="python")


def add_mutation_id(df: pd.DataFrame, mutation_col: Optional[str] = None) -> pd.DataFrame:
    if mutation_col and mutation_col in df.columns:
        ids = df[mutation_col].astype(str)
    else:
        mc = pick(df.columns, ["mutation", "mutation_id", "mut", "id"])
        if mc:
            ids = df[mc].astype(str)
        else:
            pc = pick(df.columns, ["pos", "position", "site", "residue"])
            rc = pick(df.columns, ["ref", "wildtype", "wt", "aa_ref", "wildtype_aa"])
            ac = pick(df.columns, ["alt", "mutant", "mut_aa", "aa_alt", "mutant_aa"])
            if not (pc and rc and ac):
                raise ValueError(f"Cannot find mutation ids. Columns: {list(df.columns)}")
            ids = (df[rc].astype(str).str.upper() + df[pc].astype(int).astype(str)
                   + df[ac].astype(str).str.upper())
    out = df.copy()
    out["mutation"] = ids.str.strip()
    return out


def read_mutation_table(path, value_col: str, mutation_col: Optional[str] = None,
                        filters: Optional[Dict] = None, agg: str = "mean") -> pd.Series:
    """-> Series indexed by mutation id with numeric values (duplicates aggregated)."""
    df = read_any(path)
    for col, val in (filters or {}).items():
        df = df[df[col] == val]
    df = add_mutation_id(df, mutation_col)
    if value_col not in df.columns:
        raise ValueError(f"value_col '{value_col}' not in {path}. Columns: {list(df.columns)}")
    s = pd.to_numeric(df[value_col], errors="coerce")
    s.index = df["mutation"].values
    s = s.dropna()
    return s.groupby(level=0).agg(agg).rename(value_col)


def read_labeled_mutations(path) -> pd.DataFrame:
    """Train/holdout file -> DataFrame with 'mutation' and integer 'label' (+ extra columns)."""
    df = add_mutation_id(read_any(path))
    lc = pick(df.columns, ["label", "y", "is_positive", "positive", "escape_label", "target"])
    if lc is None:
        raise ValueError(f"No label column in {path}. Columns: {list(df.columns)}")
    df = df.copy()
    df["label"] = df[lc].astype(int)
    return df


def read_site_table(path, pos_col: str, value_col: str) -> pd.Series:
    df = read_any(path)
    s = pd.to_numeric(df[value_col], errors="coerce")
    s.index = df[pos_col].astype(int).values
    return s.dropna().groupby(level=0).mean().rename(value_col)
