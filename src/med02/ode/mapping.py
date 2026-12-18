"""Map mutation scores to ODE parameters (documented heuristics)."""
from __future__ import annotations
from typing import Dict
from .model import ODEParams


def params_for(affinity: float, escape_pct: float, receptor: Dict[str, float],
               max_escape: float = 0.95, kappa: float = 5.0) -> ODEParams:
    """affinity: receptor-binding multiplier; escape_pct in [0,1] -> escape = max_escape * pct."""
    return ODEParams(affinity=affinity, escape=max(0.0, min(1.0, max_escape * escape_pct)),
                     kappa=kappa, receptor=dict(receptor))
