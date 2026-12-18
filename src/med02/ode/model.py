"""Multi-compartment, target-cell-limited within-host model (one compartment per organ).

Per organ c:  dT/dt = -beta_c T V
              dI/dt =  beta_c T V - delta I
              dV/dt =  p I - clear V - kappa A(t) (1 - escape) V + transport
beta_c = beta0 * receptor_c * affinity.  A(t) = Hill-shaped adaptive antibody response.
NOTE: parameter values are illustrative defaults; document/cite or tune them in EVAL_REPORT.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np

ORGANS = ["nasal", "lung", "gut", "cns", "liver"]


@dataclass
class ODEParams:
    beta0: float = 1.0            # base infection rate
    affinity: float = 1.0         # receptor-binding multiplier (live slider)
    escape: float = 0.0           # 0..1 fraction of antibody neutralization evaded (live slider)
    kappa: float = 5.0            # neutralization strength (live slider)
    p: float = 20.0               # virion production per infected cell
    delta: float = 0.8            # infected cell death rate (/day)
    clear: float = 5.0            # free virus clearance (/day)
    a_max: float = 1.0            # peak antibody level
    a_t50: float = 6.0            # day antibody response reaches half max
    a_hill: float = 4.0
    v0_nasal: float = 1e-3        # initial inoculum in nasal compartment
    receptor: dict = field(default_factory=lambda: {
        "nasal": 1.0, "lung": 0.8, "gut": 0.5, "cns": 0.1, "liver": 0.2})
    # transport[(src, dst)] = rate per day of virus moving src -> dst
    transport: dict = field(default_factory=lambda: {
        ("nasal", "lung"): 0.5, ("lung", "gut"): 0.1, ("lung", "cns"): 0.02, ("lung", "liver"): 0.05})


def antibody(t: float, P: ODEParams) -> float:
    return P.a_max * t**P.a_hill / (t**P.a_hill + P.a_t50**P.a_hill)


def rhs(t: float, y: np.ndarray, P: ODEParams) -> np.ndarray:
    n = len(ORGANS)
    T, I, V = y[:n], y[n:2 * n], y[2 * n:]
    A = antibody(t, P)
    dT, dI, dV = np.zeros(n), np.zeros(n), np.zeros(n)
    for i, o in enumerate(ORGANS):
        beta = P.beta0 * P.receptor[o] * P.affinity
        inf = beta * T[i] * V[i]
        dT[i] = -inf
        dI[i] = inf - P.delta * I[i]
        dV[i] = P.p * I[i] - P.clear * V[i] - P.kappa * A * (1.0 - P.escape) * V[i]
    for (s, d), rate in P.transport.items():
        si, di = ORGANS.index(s), ORGANS.index(d)
        flow = rate * V[si]
        dV[si] -= flow
        dV[di] += flow
    return np.concatenate([dT, dI, dV])


def y0(P: ODEParams) -> np.ndarray:
    n = len(ORGANS)
    T = np.ones(n)
    I = np.zeros(n)
    V = np.zeros(n)
    V[0] = P.v0_nasal
    return np.concatenate([T, I, V])
