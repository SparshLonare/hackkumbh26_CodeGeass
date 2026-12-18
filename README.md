# HackKumbh 2026 - MED-02: Pathogen escape, tropism and in-body spread simulator

Scope: SARS-CoV-2 spike RBD. See AGENT_CONTEXT.md for rules and SPLIT.md for the temporal split.

## Quick start
```bash
make setup
source .venv/bin/activate
make data      # download datasets
make cache     # cache ESM2 weights for offline use
make split     # build temporal train/holdout split
make eval      # AUROC / Recall vs random, 5 seeds
make api       # start backend on :8000
cd frontend && npm install && npm run dev
```

## One-line reproduce command (judges)
`python scripts/run_eval.py --seeds 0 1 2 3 4`

## Layout
See AGENT_CONTEXT.md.

## Docs
- AGENT_CONTEXT.md: rules and priorities for the coding agent
- docs/PROMPTS.md: ordered Antigravity prompts for each module
- docs/ROLES.md: who owns what
