from dataclasses import replace
from src.med02.ode.model import ODEParams
from src.med02.ode.simulate import simulate


def peak(res, organ="lung"):
    return max(res["viral_load"][organ])


def test_affinity_raises_peak():
    lo = simulate(ODEParams(affinity=0.5))
    hi = simulate(ODEParams(affinity=1.5))
    assert peak(hi) > peak(lo)


def test_neutralization_lowers_peak():
    weak = simulate(ODEParams(kappa=0.5))
    strong = simulate(ODEParams(kappa=20.0))
    assert peak(strong) < peak(weak)


def test_escape_restores_virus():
    blocked = simulate(ODEParams(kappa=20.0, escape=0.0))
    escaped = simulate(ODEParams(kappa=20.0, escape=0.9))
    assert peak(escaped) > peak(blocked)
