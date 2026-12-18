# Context for the coding agent (read this first)

Project: HackKumbh 2026, track MED-02 "Predictive pathogen escape, host-entry and in-body tropism simulator".
24-hour hackathon. Coding window 9:00 AM 18 Dec to 9:00 AM 19 Dec 2026. Code freeze target: 8:00 AM.

## What we are building
Scope: SARS-CoV-2 spike RBD only. A tool that takes a FASTA of mutants and returns:
1. Escape risk + viability score per mutation (ranked).
2. Organ tropism profile (nasal, lung, gut, cns, liver) from receptor expression x binding change.
3. Coupled within-host ODE curves per organ that react live to receptor affinity and antibody neutralization.
4. Conserved, low-escape vulnerability sites (for vaccine/drug targets), shown on a 3D protein.
5. EVAL_REPORT.md with temporal-holdout AUROC and Recall vs a random baseline.

## Hard rules (violations disqualify)
- NO post-cutoff data in training, feature fitting, thresholds or model selection. Boundary lives in SPLIT.md.
- NO LLM in the core predictor. Escape ranking and ODEs must be real computation. LLM only for narration text.
- NO hardcoded demo files, lookup tables, or branches keyed to a specific input.
- Fix and log every random seed (see src/med02/utils/seed.py). Report mean +/- std over 5 seeds.
- Everything must run offline: cache ESM weights and datasets (scripts/cache_models.py).
- Do not change code after the freeze tag.

## Priority order if time is short
1. Escape ranking with a real AUROC number vs random
2. FASTA upload -> mutation calling -> scores end to end
3. ODE with live sliders (affinity, neutralization)
4. Tropism map
5. Conserved sites
6. 3D visuals / polish

## Layout
- src/med02/data      FASTA parsing, alignment, mutation calling, splits
- src/med02/escape    ESM2 scoring, features, model, viability
- src/med02/tropism   receptor tables, tropism score
- src/med02/ode       multi-compartment ODE model + simulation
- src/med02/conserved conservation + accessibility -> vulnerable sites
- src/med02/eval      metrics + baselines
- src/med02/pipeline.py  single entry point: fasta -> results dict
- api/                FastAPI endpoints
- frontend/           React (Vite) UI
- scripts/            download, cache, split, eval
- tests/              pytest (fasta, ode, leakage)

## Conventions
- Python 3.11, type hints, small pure functions, docstrings stating inputs/outputs.
- Every function that uses randomness takes a `seed` argument.
- Config in configs/config.yaml, never hardcode paths.
- Keep `main` always runnable; commit small and often.
