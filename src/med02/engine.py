"""Backend engine: loads reference, ESM scores, tables and models ONCE; scores FASTA inputs live.

Everything is computed at run time from the uploaded sequences. No lookups keyed to inputs.
"""
from __future__ import annotations
import logging
from pathlib import Path
from typing import Callable, Optional
import numpy as np
import pandas as pd
from Bio import SeqIO

from .conserved.sites import conservation_from_msa, rank_sites
from .data.fasta import mutations_from_fasta
from .data.tables import read_mutation_table, read_site_table
from .escape.esm_scoring import get_llr
from .escape.features import FeatureBuilder, compute_stats
from .escape.model import UnsupervisedEscape, load_bundle, predict_supervised
from .ode.mapping import params_for
from .ode.model import ORGANS
from .ode.simulate import simulate
from .tropism.receptors import load_receptor_levels
from .tropism.tropism_score import affinity_factor, tropism_profile
from .utils.backend_config import resolve

log = logging.getLogger("med02.engine")


class Engine:
    def __init__(self, cfg: dict, llr_provider: Optional[Callable] = None, load_supervised: bool = True):
        self.cfg = cfg
        self.warnings: list = []
        self.full_ref = self._load_reference()
        self.start, self.end = cfg["rbd_range"]
        self.window = self.full_ref[self.start - 1: self.end]
        if len(self.window) != self.end - self.start + 1:
            raise ValueError("rbd_range does not fit inside the reference sequence")
        provider = llr_provider or (lambda s: get_llr(s, cfg["esm"], self.path(cfg["esm"]["cache_dir"])))
        self.llr, self.backend = provider(self.window)
        if str(self.backend).startswith("blosum"):
            self.warnings.append("ESM2 unavailable: using BLOSUM62 fallback (weaker predictions)")

        t = cfg["tables"]
        self.dms_bind = self._opt_mut_table("dms_binding", t["dms_binding"])
        self.dms_expr = self._opt_mut_table("dms_expression", t["dms_expression"])
        self.site_access = self._opt_site_table(t["site_features"])
        self.levels, self.levels_source = load_receptor_levels(
            self.path(t["receptor_expression"]["path"]), cfg["organ_map"], cfg.get("receptor_genes", ("ACE2", "TMPRSS2")))
        if self.levels_source.startswith("default"):
            self.warnings.append("receptor table missing: using default organ receptor levels")
        msa = self.path(t["conservation_msa"]["path"])
        self.conservation = conservation_from_msa(msa, self.start, len(self.window)) if msa.exists() else None

        self.builder = self.make_builder()
        self.universe = self.builder.universe()
        self.stats = compute_stats(self.universe)
        self.unsup = UnsupervisedEscape(self.stats)
        self.universe_scores = self.unsup.score(self.universe)
        self._sorted = np.sort(self.universe_scores.values)
        self.universe_pct = pd.Series(np.searchsorted(self._sorted, self.universe_scores.values, side="right")
                                      / len(self._sorted), index=self.universe.index)
        self.sup = None
        if load_supervised and cfg["model"].get("use_supervised", True):
            self.sup = load_bundle(self.path(cfg["model"]["bundle_path"]))
            if self.sup is None:
                self.warnings.append("no trained supervised model found: using unsupervised EVEscape-style score")
        self._sites = None

    # ---------- helpers ----------
    def path(self, rel) -> Path:
        return resolve(self.cfg, rel)

    def _load_reference(self) -> str:
        r = self.cfg["reference"]
        recs = list(SeqIO.parse(str(self.path(r["fasta"])), "fasta"))
        return str(recs[r.get("record_index", 0)].seq).upper().replace("-", "").replace("*", "")

    def _opt_mut_table(self, name, tcfg):
        p = self.path(tcfg["path"])
        if not p.exists():
            self.warnings.append(f"table '{name}' not found at {tcfg['path']} (feature disabled)")
            return None
        return read_mutation_table(p, tcfg["value_col"], tcfg.get("mutation_col"), tcfg.get("filters"))

    def _opt_site_table(self, tcfg):
        p = self.path(tcfg["path"])
        if not p.exists():
            self.warnings.append("site accessibility table not found (access component disabled)")
            return None
        return read_site_table(p, tcfg["pos_col"], tcfg["value_col"])

    def make_builder(self, mask_ids=()) -> FeatureBuilder:
        return FeatureBuilder(self.window, self.start, self.llr, self.dms_bind, self.dms_expr,
                              self.site_access, mask_ids)

    def status(self) -> dict:
        return {"esm_backend": self.backend, "rbd_range": [self.start, self.end],
                "window_length": len(self.window), "receptor_source": self.levels_source,
                "supervised_model": (self.sup or {}).get("name"),
                "supervised_cv_auroc": (self.sup or {}).get("cv_auroc"),
                "features_available": sorted(self.stats.keys()), "warnings": self.warnings}

    # ---------- scoring ----------
    def score_mutations(self, ids) -> pd.DataFrame:
        ids = list(dict.fromkeys(ids))
        f = self.builder.featurize(ids)
        comps = self.unsup.components(f)
        raw = self.unsup.score(f)
        pct = pd.Series(np.searchsorted(self._sorted, raw.values, side="right") / len(self._sorted), index=f.index)
        out = pd.DataFrame(index=f.index)
        out["in_window"] = f["in_window"]
        out["viability"] = self.unsup.viability(f)
        out["escape_score"] = raw
        out["escape_pct"] = pct
        out["escape_prob"] = np.nan
        if self.sup is not None and f["in_window"].any():
            out.loc[f["in_window"], "escape_prob"] = predict_supervised(self.sup, f[f["in_window"]])
        out["risk"] = out["escape_prob"].where(out["escape_prob"].notna(), out["escape_pct"])
        out.loc[~out["in_window"], ["viability", "escape_score", "escape_pct", "risk"]] = np.nan
        out["esm_llr"] = f["esm_llr"]
        out["dms_bind"] = f["dms_bind"]
        for c in comps.columns:
            out[f"z_{c}"] = comps[c]
        return out

    def tropism_for(self, dms_bind) -> dict:
        tc = self.cfg["tropism"]
        factor, known = affinity_factor(dms_bind, tc["affinity_gain"], tc["affinity_clip"])
        prof = tropism_profile(self.levels, factor, tc["gain_threshold"], tc["loss_threshold"])
        prof["affinity_from_dms"] = known
        return prof

    def sites(self, top_n: Optional[int] = None) -> list:
        if self._sites is None:
            sc = self.cfg["sites"]
            self._sites = rank_sites(self.universe, self.universe_pct, self.site_access, self.conservation,
                                     sc["weights"], max(sc["top_n"], 50))
        n = top_n or self.cfg["sites"]["top_n"]
        return self._sites.head(n).replace({np.nan: None}).to_dict("records")

    def simulate_mutation(self, factor: float, escape_pct: float, kappa: float = 5.0) -> dict:
        oc = self.cfg["ode"]
        P = params_for(factor, escape_pct, self.levels, oc["max_escape"], kappa)
        return simulate(P, oc["days"], oc["n_points"])

    # ---------- main entry ----------
    def analyze(self, fasta_text: str, top_n: int = 25) -> dict:
        if not fasta_text or not fasta_text.strip():
            raise ValueError("Empty FASTA input")
        calls = mutations_from_fasta(fasta_text, self.full_ref, 1)
        if not calls:
            raise ValueError("No FASTA records found")
        all_ids = [str(m) for v in calls.values() for m in v["mutations"]]
        scored = self.score_mutations(all_ids) if all_ids else pd.DataFrame()
        records = []
        for rid, v in calls.items():
            muts = [str(m) for m in v["mutations"]]
            risks = [float(scored.loc[m, "risk"]) for m in muts
                     if m in scored.index and not np.isnan(scored.loc[m, "risk"])]
            records.append({"record": rid, "n_mutations": len(muts), "mutations": muts, "indels": v["indels"],
                            "record_risk": max(risks) if risks else 0.0})
        mut_rows = []
        for mid, r in scored.iterrows():
            row = {"mutation": mid, "in_scored_region": bool(r["in_window"])}
            if r["in_window"]:
                trop = self.tropism_for(r["dms_bind"])
                row.update({"risk": _f(r["risk"]), "escape_pct": _f(r["escape_pct"]), "escape_prob": _f(r["escape_prob"]),
                            "viability": _f(r["viability"]), "esm_llr": _f(r["esm_llr"]),
                            "affinity_factor": trop["fold_change"], "affinity_from_dms": trop["affinity_from_dms"],
                            "tropism": trop["mutant"], "tropism_shift": trop["shift_flag"]})
            mut_rows.append(row)
        mut_rows.sort(key=lambda x: (x.get("risk") is None, -(x.get("risk") or 0)))
        oc = self.cfg["ode"]
        ode = {"wildtype": simulate(params_for(1.0, 0.0, self.levels, oc["max_escape"]), oc["days"], oc["n_points"]),
               "mutants": []}
        for row in [r for r in mut_rows if r.get("risk") is not None][: oc["top_mutants"]]:
            ode["mutants"].append({"mutation": row["mutation"],
                                   "curves": self.simulate_mutation(row["affinity_factor"], row["escape_pct"])})
        return {"records": sorted(records, key=lambda r: -r["record_risk"]),
                "mutations": mut_rows[:top_n], "n_mutations_total": len(mut_rows),
                "ode": ode, "conserved_sites": self.sites(), "organs": ORGANS,
                "receptor_levels": self.levels, "status": self.status()}


def _f(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else float(x)
