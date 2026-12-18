# EVAL_REPORT.md

## 1. Track & team
- Track: MED-02, Predictive pathogen escape, host-entry and in-body tropism simulator
- Team name and members:
- Public repo URL + freeze commit: <git SHA tagged at submission>
- Live app URL or run command: `make api` + `npm run dev`

## 2. Dataset & split hygiene
- Datasets and exact versions (file names, sizes):
- Train / dev / holdout definition (see SPLIT.md):
- Seeds: 0,1,2,3,4
- Confirmation: no holdout/judge input seen before the stage run

## 3. Quantitative table vs. mandatory baselines
| Metric | Our result (mean +/- std) | Random baseline | Delta | Target met? |
|---|---:|---:|---:|:---:|
| Temporal-holdout AUROC | | 0.50 | | |
| Temporal-holdout Recall@k | | | | |
| AUPRC | | | | |
| DMS escape AUROC | | | | |

## 4. Ablation / failure analysis
- Biggest single gain (ablation):
- Known failure modes:

## 5. Hardware & runtime notes
- CPU/GPU/RAM, cold-start and per-input latency:
- Offline readiness (Wi-Fi off test):

## 6. Live demo reproducibility command
`python scripts/run_eval.py --seeds 0 1 2 3 4`
