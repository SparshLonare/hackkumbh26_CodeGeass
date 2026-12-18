# Backend quick guide

## Order of operations
1. Put data in place (or let your agent fetch it), then edit `configs/backend.yaml` (paths, value columns, rbd_range, organ_map).
2. `python scripts/check_data.py`      # shows what is found, id formats, id coverage, leakage check
3. (optional) `python scripts/compute_rsa.py --pdb <rbd_complex.pdb> --chain <RBD chain> --out data/raw/structure/site_rsa.csv`
4. `python scripts/cache_models.py`     # cache ESM2 weights for offline use
5. `python scripts/train_escape.py --seed 42`    # trains on TRAIN only -> models/escape_model.joblib
6. `python scripts/run_eval.py --seeds 0 1 2 3 4`  # holdout metrics + ablations -> outputs/eval_results.json
7. `uvicorn api.main:app --port 8000`   # endpoints: /status /analyze /simulate /simulate_compare /sites

## Endpoints
- POST /analyze (file upload), POST /analyze_text {"fasta": "..."}
- POST /simulate {affinity, escape, kappa, days}  (live sliders)
- POST /simulate_compare {affinity, escape_pct, kappa}
- GET /sites?top_n=15, GET /status (shows ESM backend, warnings, feature availability)

## Input file expectations
- train/holdout CSV: a mutation id column (N501Y style, or pos/ref/alt) and a 0/1 label column.
  Optional boolean `recurrent` column -> "novel_only" metrics.
- dms_binding / dms_expression: mutation ids + numeric value column named in the config (PRE-CUTOFF data only).
- receptor_expression: long table with gene, tissue, value (HPA rna_tissue_consensus works).
- Everything optional degrades gracefully; /status lists what is disabled.

## Honest caveats
- ODE parameters and the affinity gain are illustrative heuristics: tune and document.
- Tropism magnitude scales with ACE2 binding; the relative organ profile comes from receptor levels.
- Eval-time features use the pre-cutoff DMS values of holdout mutations (not labels); state this in EVAL_REPORT.
