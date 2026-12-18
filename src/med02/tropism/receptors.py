"""Per-organ receptor level in [0,1] from an HPA/GTEx long table (gene, tissue, value).

level[organ] = sqrt(ACE2_norm * TMPRSS2_norm)  (geometric mean; falls back to ACE2 alone if a gene
is missing), where each gene is averaged over the tissues mapped to the organ and normalised by
its maximum across the five organs. If the file is missing, ODE defaults are used (flagged).
"""
from __future__ import annotations
from typing import Dict, Tuple
import numpy as np
from ..data.tables import pick, read_any
from ..ode.model import ODEParams, ORGANS


def load_receptor_levels(path, organ_map: Dict[str, list], genes=("ACE2", "TMPRSS2")) -> Tuple[Dict[str, float], str]:
    default = dict(ODEParams().receptor)
    if path is None or not path.exists():
        return default, "default (no receptor table found)"
    df = read_any(path)
    gc = pick(df.columns, ["gene name", "gene_name", "gene", "symbol"])
    tc = pick(df.columns, ["tissue", "organ"])
    vc = pick(df.columns, ["ntpm", "ntpx", "value", "expression", "tpm"])
    if not (gc and tc and vc):
        raise ValueError(f"receptor table needs gene/tissue/value columns; found {list(df.columns)}")
    df = df[df[gc].astype(str).str.upper().isin([g.upper() for g in genes])].copy()
    df[tc] = df[tc].astype(str).str.lower()
    per_gene = {}
    for g in genes:
        sub = df[df[gc].astype(str).str.upper() == g.upper()]
        vals = {}
        for organ in ORGANS:
            names = [n.lower() for n in organ_map.get(organ, [])]
            v = sub[sub[tc].isin(names)][vc].astype(float)
            vals[organ] = float(v.mean()) if len(v) else np.nan
        mx = np.nanmax(list(vals.values())) if not all(np.isnan(list(vals.values()))) else np.nan
        per_gene[g] = {o: (vals[o] / mx if mx and mx > 0 else np.nan) for o in ORGANS}
    levels = {}
    for organ in ORGANS:
        vals = [per_gene[g][organ] for g in genes if not np.isnan(per_gene[g][organ])]
        levels[organ] = float(np.sqrt(np.prod(vals)) if len(vals) > 1 else (vals[0] if vals else default[organ]))
    missing = [o for o in ORGANS if all(np.isnan(per_gene[g][o]) for g in genes)]
    src = "HPA/GTEx table" + (f" (defaults used for: {missing})" if missing else "")
    return levels, src
