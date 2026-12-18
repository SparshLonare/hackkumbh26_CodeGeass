from __future__ import annotations
import numpy as np
from scipy.integrate import solve_ivp
from .model import ODEParams, ORGANS, rhs, y0


def simulate(P: ODEParams, days: float = 30.0, n_points: int = 300) -> dict:
    """Return {"t": [...], "viral_load": {organ: [...]}} - JSON-friendly for the API/UI."""
    t_eval = np.linspace(0, days, n_points)
    sol = solve_ivp(rhs, (0, days), y0(P), t_eval=t_eval, args=(P,), method="LSODA", rtol=1e-8, atol=1e-12)
    n = len(ORGANS)
    V = sol.y[2 * n:]
    return {"t": sol.t.tolist(), "viral_load": {o: V[i].tolist() for i, o in enumerate(ORGANS)}}
