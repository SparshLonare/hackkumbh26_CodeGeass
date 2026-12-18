"""Zero-shot ESM2 scoring (wildtype-marginals): one forward pass on the wildtype window gives
LLR[pos, aa] = log p(aa | context) - log p(wt | context) for all 20 amino acids.

Runs locally with open weights (no API). Falls back to the small ESM model, then (optionally)
to a BLOSUM62 pseudo-LLR so the demo never crashes. The backend actually used is returned/logged.
"""
from __future__ import annotations
import hashlib
import logging
from pathlib import Path
from typing import Tuple
import numpy as np

AA = "ACDEFGHIKLMNPQRSTVWY"
AA_IDX = {a: i for i, a in enumerate(AA)}
log = logging.getLogger("med02.esm")


def blosum_llr(seq: str) -> np.ndarray:
    from Bio.Align import substitution_matrices
    B = substitution_matrices.load("BLOSUM62")
    out = np.full((len(seq), 20), np.nan)
    for i, w in enumerate(seq):
        if w in AA_IDX:
            for j, a in enumerate(AA):
                out[i, j] = B[w][a] - B[w][w]
    return out


def _esm_llr(seq: str, model_name: str, device: str) -> np.ndarray:
    import torch
    import esm
    if len(seq) > 1020:
        raise ValueError("Sequence too long for ESM2 (max ~1022 tokens). Use the RBD window.")
    model, alphabet = getattr(esm.pretrained, model_name)()
    model.eval().to(device)
    conv = alphabet.get_batch_converter()
    _, _, toks = conv([("q", seq)])
    with torch.no_grad():
        logits = model(toks.to(device))["logits"][0, 1:-1]
    logp = torch.log_softmax(logits, dim=-1).cpu().numpy()
    lp = logp[:, [alphabet.get_idx(a) for a in AA]]
    out = np.full(lp.shape, np.nan)
    for i, w in enumerate(seq):
        if w in AA_IDX:
            out[i] = lp[i] - lp[i, AA_IDX[w]]
    return out


def get_llr(seq: str, esm_cfg: dict, cache_dir: Path) -> Tuple[np.ndarray, str]:
    """Return (LLR [L,20], backend_name). Cached on disk per (sequence, model)."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(seq.encode()).hexdigest()[:16]
    try:
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        device = "cpu"
    for name in [esm_cfg.get("model"), esm_cfg.get("fallback")]:
        if not name:
            continue
        f = cache_dir / f"llr_{name}_{h}.npy"
        if f.exists():
            log.info("ESM cache hit: %s", f.name)
            return np.load(f), name
        try:
            llr = _esm_llr(seq, name, device)
            np.save(f, llr)
            return llr, name
        except Exception as e:  # noqa: BLE001
            log.warning("ESM model %s failed (%s)", name, e)
    if esm_cfg.get("allow_blosum_fallback", True):
        log.warning("Falling back to BLOSUM62 pseudo-LLR. Predictions are WEAKER than ESM2.")
        return blosum_llr(seq), "blosum62-fallback"
    raise RuntimeError("No ESM backend available and allow_blosum_fallback=false")
