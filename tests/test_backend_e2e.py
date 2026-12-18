"""End-to-end test on SYNTHETIC data (no ESM weights, no real datasets needed)."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.med02.engine import Engine
from src.med02.eval.evaluate import run_evaluation
from src.med02.escape.esm_scoring import AA, AA_IDX
from src.med02.escape.training import train_and_save
from src.med02.utils.backend_config import load_backend_config

L = 150
START = 10


def make_workspace(tmp: Path):
    rng = np.random.default_rng(0)
    full = "".join(rng.choice(list(AA), size=START - 1 + L + 20))
    (tmp / "data/raw/reference").mkdir(parents=True)
    (tmp / "data/raw/reference/spike_reference.fasta").write_text(f">ref\n{full}\n")
    win = full[START - 1: START - 1 + L]
    ids = [f"{w}{START + i}{a}" for i, w in enumerate(win) for a in AA if a != w]
    llr = rng.normal(-1.5, 1.0, size=(L, 20))
    for i, w in enumerate(win):
        llr[i, AA_IDX[w]] = 0.0
    fit = {mid: llr[int(mid[1:-1]) - START, AA_IDX[mid[-1]]] for mid in ids}
    # synthetic labels: positives tend to be high-fitness mutations
    order = sorted(ids, key=lambda m: -fit[m] + rng.normal(0, 0.3))
    pos = order[:60]
    neg = list(rng.choice(order[200:], size=240, replace=False))
    allids = pos + neg
    labels = [1] * len(pos) + [0] * len(neg)
    perm = rng.permutation(len(allids))
    df = pd.DataFrame({"mutation": np.array(allids)[perm], "label": np.array(labels)[perm]})
    hold = df.iloc[:100].copy()
    train = df.iloc[100:].copy()
    hold["recurrent"] = False
    (tmp / "data/processed").mkdir(parents=True)
    train.to_csv(tmp / "data/processed/train_mutations.csv", index=False)
    hold.to_csv(tmp / "data/processed/holdout_mutations.csv", index=False)
    (tmp / "data/raw/dms").mkdir(parents=True)
    pd.DataFrame({"mutation": ids, "bind": [fit[m] * 0.2 + rng.normal(0, .1) for m in ids]}).to_csv(
        tmp / "data/raw/dms/dms_binding.csv", index=False)
    pd.DataFrame({"pos": [int(m[1:-1]) for m in ids], "ref": [m[0] for m in ids], "alt": [m[-1] for m in ids],
                  "expr": [fit[m] * 0.1 for m in ids]}).to_csv(tmp / "data/raw/dms/dms_expression.csv", index=False)
    (tmp / "data/raw/structure").mkdir(parents=True)
    pd.DataFrame({"pos": range(START, START + L), "rsa": rng.random(L)}).to_csv(
        tmp / "data/raw/structure/site_rsa.csv", index=False)
    (tmp / "data/raw/receptors").mkdir(parents=True)
    rows = []
    for g, vals in {"ACE2": [5, 20, 15, 1, 3], "TMPRSS2": [8, 12, 18, 0.5, 6]}.items():
        for t, v in zip(["nasopharynx", "lung", "colon", "cerebral cortex", "liver"], vals):
            rows.append({"Gene name": g, "Tissue": t, "nTPM": v})
    pd.DataFrame(rows).to_csv(tmp / "data/raw/receptors/receptor_expression.csv", index=False)
    cfg = load_backend_config(root=tmp, path=str(Path(__file__).resolve().parents[1] / "configs/backend.yaml"))
    cfg["rbd_range"] = [START, START + L - 1]
    return cfg, full, win, llr


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("ws")
    cfg, full, win, llr = make_workspace(tmp)
    eng = Engine(cfg, llr_provider=lambda s: (llr, "fake"), load_supervised=False)
    return eng, cfg, full, win


def test_training_and_eval(world):
    eng, cfg, *_ = world
    b = train_and_save(eng, seed=1, save=True)
    assert b["name"] in ("logreg", "rf") and max(b["cv_auroc"].values()) > 0.5
    res = run_evaluation(eng, seeds=[0, 1], ks=[10, 20])
    s = res["subsets"]["all"]
    assert 0.3 < s["random"]["auroc"]["mean"] < 0.7
    assert s["esm_llr_only"]["auroc"]["mean"] > 0.6          # synthetic signal is learnable
    assert "supervised" in s and "ablate_no_fitness" in s
    assert "novel_only" in res["subsets"]


def test_no_leakage_guard(world):
    eng, cfg, *_ = world
    from src.med02.data.tables import read_labeled_mutations
    tr = read_labeled_mutations(eng.path(cfg["processed"]["train"]))
    ho = read_labeled_mutations(eng.path(cfg["processed"]["holdout"]))
    assert not (set(tr["mutation"]) & set(ho["mutation"]))
    # masked builder must blank DMS values for holdout ids
    fb = eng.make_builder(mask_ids=ho["mutation"])
    f = fb.featurize(ho["mutation"].tolist()[:5])
    assert f["dms_bind"].isna().all()


def test_analyze_fasta(world):
    eng, cfg, full, win = world
    eng.sup = None
    from src.med02.escape.model import load_bundle
    eng.sup = load_bundle(eng.path(cfg["model"]["bundle_path"]))
    q = list(full)
    q[START + 4] = "W" if q[START + 4] != "W" else "A"   # inside window
    q[2] = "W" if q[2] != "W" else "A"                    # outside window
    out = eng.analyze(f">mut1\n{''.join(q)}\n>wt\n{full}\n")
    assert {r["record"] for r in out["records"]} == {"mut1", "wt"}
    inw = [m for m in out["mutations"] if m["in_scored_region"]]
    assert inw and 0 <= inw[0]["risk"] <= 1
    assert any(not m["in_scored_region"] for m in out["mutations"])
    assert out["ode"]["wildtype"]["viral_load"]["lung"] and out["ode"]["mutants"]
    assert len(out["conserved_sites"]) == cfg["sites"]["top_n"]
    assert out["status"]["supervised_model"] in ("logreg", "rf")


def test_bad_inputs(world):
    eng, *_ = world
    with pytest.raises(ValueError):
        eng.analyze("")
    with pytest.raises(ValueError):
        eng.analyze("   \n")


def test_api(world):
    eng, cfg, full, win = world
    from src.med02.pipeline import set_engine
    from api.main import app
    set_engine(eng)
    c = TestClient(app)
    assert c.get("/health").json()["ok"]
    assert "esm_backend" in c.get("/status").json()
    lo = c.post("/simulate", json={"affinity": 0.5}).json()
    hi = c.post("/simulate", json={"affinity": 1.5}).json()
    assert max(hi["viral_load"]["lung"]) > max(lo["viral_load"]["lung"])
    cmp_ = c.post("/simulate_compare", json={"affinity": 1.4, "escape_pct": 0.9}).json()
    assert max(cmp_["mutant"]["viral_load"]["lung"]) > max(cmp_["wildtype"]["viral_load"]["lung"])
    q = list(full); q[START + 6] = "W" if q[START + 6] != "W" else "A"
    r = c.post("/analyze", files={"file": ("m.fasta", f">m\n{''.join(q)}\n", "text/plain")})
    assert r.status_code == 200 and r.json()["mutations"]
    assert c.post("/analyze", files={"file": ("e.fasta", "", "text/plain")}).status_code == 400
    assert len(c.get("/sites?top_n=5").json()) == 5
