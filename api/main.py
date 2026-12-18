"""FastAPI backend. Run:  uvicorn api.main:app --port 8000"""
from __future__ import annotations
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from src.med02.ode.mapping import params_for
from src.med02.ode.model import ODEParams
from src.med02.ode.simulate import simulate
from src.med02.pipeline import get_engine

app = FastAPI(title="MED-02 Escape, Tropism and In-body Spread Simulator")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ODEInput(BaseModel):
    affinity: float = 1.0
    escape: float = 0.0
    kappa: float = 5.0
    days: float = 30.0


class CompareInput(BaseModel):
    affinity: float = 1.0
    escape_pct: float = 0.0
    kappa: float = 5.0


class TextInput(BaseModel):
    fasta: str
    top_n: int = 25


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/status")
def status():
    return get_engine().status()


@app.post("/simulate")
def simulate_endpoint(inp: ODEInput):
    """Live sliders: curves respond quantitatively to affinity, escape and neutralization."""
    levels = get_engine().levels if _engine_ready() else None
    P = ODEParams(affinity=inp.affinity, escape=inp.escape, kappa=inp.kappa)
    if levels:
        P.receptor = dict(levels)
    return simulate(P, days=inp.days)


@app.post("/simulate_compare")
def simulate_compare(inp: CompareInput):
    e = get_engine()
    return {"wildtype": e.simulate_mutation(1.0, 0.0, inp.kappa),
            "mutant": e.simulate_mutation(inp.affinity, inp.escape_pct, inp.kappa)}


@app.post("/analyze")
async def analyze(file: UploadFile = File(...), top_n: int = 25):
    raw = await file.read()
    try:
        text = raw.decode("utf-8", errors="replace")
        return get_engine().analyze(text, top_n=top_n)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/analyze_text")
def analyze_text(inp: TextInput):
    try:
        return get_engine().analyze(inp.fasta, top_n=inp.top_n)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/sites")
def sites(top_n: int = 15):
    return get_engine().sites(top_n)


def _engine_ready() -> bool:
    try:
        get_engine()
        return True
    except Exception:  # noqa: BLE001  (sliders still work with default receptors)
        return False
