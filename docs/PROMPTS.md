# Antigravity prompts (paste in order; run `pytest -q` and commit after each)

## Prompt 0: shared preamble (once)
```
Read AGENT_CONTEXT.md, SPLIT.md, configs/config.yaml and README.md before doing anything.
These are binding rules for every task in this repo:
- No post-cutoff data in training, feature fitting, thresholds or model selection.
- No LLM in the core predictor. No hardcoded demo inputs or lookup tables keyed to specific mutations.
- Every random process takes a seed and calls src/med02/utils/seed.py.
- Never invent dataset URLs or file formats. If you are unsure of a source, say so and ask me.
- Keep main runnable. After each task run `pytest -q` and report the result.
- Do not modify files outside the scope I name in each task.
Reply "ready" and summarize these rules in 5 lines.
```

## Prompt 1: data sources and loaders
```
Task: data layer. Scope: scripts/download_data.py, src/med02/data/loaders.py, data/raw/MANIFEST.md.

Goal: get the real datasets for SARS-CoV-2 spike RBD into data/raw/:
1. Bloom Lab deep mutational scanning (DMS): antibody escape, ACE2 binding, and expression.
2. EVEscape open datasets for SARS-CoV-2.
3. Human Protein Atlas and/or GTEx tables for ACE2 and TMPRSS2 expression in nasal, lung, gut, brain (cns), liver.
4. The reference spike protein FASTA (Wuhan-Hu-1) saved to data/raw/reference/spike_reference.fasta.

Steps: first LIST the exact sources you plan to use (official repositories or portals, with file names) and wait for my confirmation before downloading. Then implement downloads with checksums/sizes written to data/raw/MANIFEST.md.
Then implement loaders returning tidy pandas DataFrames keyed by (pos, ref, alt), with a column for the assay and, where available, the date or variant era of each label.
Do NOT split anything yet.
Acceptance: each loader prints shape and head(); MANIFEST.md lists file name, size and source.
```

## Prompt 2: temporal split
```
Task: temporal split. Scope: scripts/build_split.py, src/med02/data/splits.py, SPLIT.md, tests/test_leakage.py.

Goal: build a strict pre-Omicron vs post-cutoff split using the cutoff in configs/config.yaml.
- TRAIN/TUNE: only labels and measurements known before the cutoff (e.g. DMS on the pre-Omicron backbone).
- HOLDOUT (evaluation only): mutations that later appeared in Variants of Concern (positive labels) plus a set of non-escape mutations as negatives, and the DMS escape labels designated for evaluation.
Write the processed files to data/processed/. Call assert_no_overlap on the ids.
Fill SPLIT.md with exact definitions: what is in train, what is in holdout, and why this prevents leakage. Flag any place where leakage is possible and explain it (for example: DMS measured on one backbone, or ESM2 pretraining date).
Add a test that fails if any holdout mutation id appears in the training file.
Acceptance: pytest passes, SPLIT.md has no TODOs, and you print class counts for train and holdout.
```

## Prompt 3: ESM2 scoring
```
Task: zero-shot ESM2 scoring. Scope: src/med02/escape/esm_scoring.py and a test.

Implement llr_matrix(sequence, model_name): use the fair-esm library and the wildtype-marginals approach:
one forward pass on the wildtype sequence, then LLR[pos, aa] = log p(aa | context) - log p(wt | context), for all 20 amino acids.
Requirements:
- Model name from config; if the large model fails to load or runs out of memory, automatically fall back to esm2_t12_35M_UR50D and log which one was used.
- Cache results to data/cache/ keyed by sequence hash and model name.
- Provide score_mutation(llr, Mutation) -> float.
- Seeded and deterministic. Works on CPU (note runtime).
- Add a small test with a short synthetic sequence and the small model.
Acceptance: prints shape [L, 20], runtime, and the top 5 and bottom 5 mutations on the RBD.
```

## Prompt 4: escape and viability model, with evaluation
```
Task: escape model and evaluation. Scope: src/med02/escape/*, src/med02/eval/*, scripts/run_eval.py.

Build, in this order, and report numbers after each step:
1. Baselines: random scores, and ESM LLR alone.
2. EVEscape-style score = fitness (ESM LLR plus ACE2 binding and expression DMS) x antibody-site accessibility x chemical dissimilarity. Feature engineering uses PRE-CUTOFF data only.
3. Optional light supervised layer (logistic regression or gradient boosting) fit on pre-cutoff labels with seeded cross-validation. No tuning on the holdout.
4. viability.py: a viability score from ACE2 binding and expression.
Evaluate on the holdout: AUROC, AUPRC, Recall@k, versus random averaged over 5 seeds. run_eval.py must print mean +/- std over seeds 0-4 and save a JSON of results to outputs/.
Add an ablation table (each component removed).
Acceptance: run_eval.py runs end to end with one command, and shows our scores vs random clearly.
```

## Prompt 5: tropism
```
Task: tropism mapper. Scope: src/med02/tropism/*.

1. receptors.py: build per-organ relative receptor levels (0 to 1) for nasal, lung, gut, cns, liver from the HPA/GTEx tables, combining ACE2 and TMPRSS2 in a documented way (explain the formula in the docstring and the final report notes).
2. tropism_score.py: tropism[organ] = receptor_level[organ] x affinity_factor(mutation), where affinity_factor comes from the ACE2-binding DMS change for that mutation (pre-cutoff data only). Return a dict per mutation and flag organs whose tropism shifts versus wildtype beyond a stated threshold.
3. Feed receptor levels into ODEParams.receptor so the ODE uses real data instead of the defaults.
Add tests: higher ACE2 organ gets higher tropism; a mutation that lowers binding lowers tropism everywhere.
Acceptance: print a 5-organ table for 5 example mutations.
```

## Prompt 6: ODE finishing and API
```
Task: within-host ODE and API. Scope: src/med02/ode/*, api/main.py, tests/test_ode.py.

The multi-compartment ODE already exists. Do the following:
1. Add a function that maps a mutation's scores to ODE params: affinity from the tropism/binding factor, escape from the escape score (scaled 0 to 1, documented).
2. Add a comparison endpoint: POST /simulate_compare returns wildtype and mutant curves together.
3. Keep POST /simulate for the live sliders (affinity, escape, kappa). Return JSON that is cheap to plot.
4. Add tests: curves change monotonically in the expected direction for each slider, and total viral load is non-negative.
5. Add a short docstring section listing every parameter, its units, and that values are illustrative defaults to be tuned.
Acceptance: pytest passes, and calling /simulate with different sliders returns clearly different curves in under 1 second.
```

## Prompt 7: conserved sites
```
Task: conserved low-escape vulnerability sites. Scope: src/med02/conserved/sites.py.

Rank RBD sites by: low predicted escape (from our escape model) + low mutational tolerance (ESM and/or conservation across related sarbecovirus sequences) + surface accessibility.
- If you need sarbecovirus sequences or a structure file (for example the RBD-ACE2 complex), tell me the exact sources first. Do not guess IDs.
- Output a ranked list with a score breakdown per site, plus a list of residue numbers for 3D highlighting.
- Compute everything at run time from data files, no hardcoded site lists.
Acceptance: prints the top 15 sites with their component scores.
```

## Prompt 8: pipeline and /analyze
```
Task: end-to-end pipeline. Scope: src/med02/pipeline.py, api/main.py.

Implement run_pipeline(fasta_text) that:
1. Parses the FASTA and calls mutations against the reference (fasta.py). Must handle protein or DNA, multiple records, fragments, gaps, ambiguous residues, odd headers, and empty or malformed files with a clear error.
2. For every mutation: escape score, viability, tropism profile.
3. Returns a ranked list, the ODE curves for the top mutants versus wildtype, and the conserved sites.
Wire POST /analyze to this. Everything must compute at run time with no cached answers keyed to input files.
Add tests with a small synthetic mutant FASTA.
Acceptance: uploading a FASTA to /analyze returns the full JSON in a few seconds.
```

## Prompt 9: frontend
```
Task: React + Vite frontend. Scope: frontend/ only.

Create the app with:
1. FASTA upload and a ranked table (mutation, escape, viability, tropism per organ, colored badges).
2. Organ viral-load plot (Plotly) with three sliders (receptor affinity, escape, neutralization) calling POST /simulate with debounce; curves update live.
3. 3D protein viewer (3Dmol.js) highlighting top-risk mutations in red and conserved sites in green.
4. A simple body or compartment diagram that shades organs by tropism.
5. High-contrast clean layout, loading and error states.
Backend is at http://localhost:8000. Keep the code simple and readable.
Acceptance: I can upload a FASTA and see the table, curves, 3D view, and moving a slider changes the graph immediately.
```

## Prompt 10: stress test, offline, report
```
Task: stress test and submission prep. Scope: tests/, scripts/, EVAL_REPORT.md.

1. Build a synthetic "blind" test FASTA generator (script, not a hardcoded file): mixes known escape/tropism mutations from the holdout positives with neutral decoys. Run the pipeline and report how well it separates them (AUROC, precision at top k).
2. Try bad inputs (empty file, gaps, lowercase, DNA, huge multi-record file) and fix failures.
3. Make sure everything runs with Wi-Fi off: cache ESM weights and data, check no network call happens at runtime. Report cold-start and per-input latency.
4. Fill EVAL_REPORT.md with real numbers from outputs/ (do not invent numbers). Leave the freeze SHA blank for me.
Acceptance: `python scripts/run_eval.py --seeds 0 1 2 3 4` reproduces the report table.
```

## Recovery prompt (use if the agent breaks a rule)
```
Stop. Re-read AGENT_CONTEXT.md. Tell me which rule you just broke or which file outside the task scope you touched.
Revert those changes, re-run `pytest -q`, and continue only within the named scope.
```
