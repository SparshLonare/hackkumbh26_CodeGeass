"""tropism[organ] = receptor_level[organ] * affinity_factor(mutation).

affinity_factor = exp(gain * dms_bind) clipped (dms_bind: pre-cutoff ACE2-binding DMS change, higher = tighter).
Missing DMS value -> factor 1.0 (flagged). HEURISTIC: gain is a tunable assumption; document it.
LIMITATION: with ACE2 as the only receptor the factor is organ-independent, so the *relative* organ
profile is fixed by receptor levels; a mutation changes the overall magnitude per organ.
"""
from __future__ import annotations
import math
from typing import Dict
from ..ode.model import ORGANS


def affinity_factor(dms_bind, gain: float, clip) -> tuple:
    if dms_bind is None or (isinstance(dms_bind, float) and math.isnan(dms_bind)):
        return 1.0, False
    f = math.exp(gain * float(dms_bind))
    return min(max(f, clip[0]), clip[1]), True


def tropism_profile(levels: Dict[str, float], factor: float, gain_thr: float, loss_thr: float) -> dict:
    wt = {o: levels[o] for o in ORGANS}
    mut = {o: levels[o] * factor for o in ORGANS}
    flag = "gain" if factor >= gain_thr else "loss" if factor <= loss_thr else "none"
    return {"wildtype": wt, "mutant": mut, "fold_change": factor, "shift_flag": flag}
