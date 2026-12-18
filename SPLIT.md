# Temporal mutation split

## Boundary and scope

- Scope is SARS-CoV-2 Wuhan-Hu-1 spike RBD substitutions, inclusive residues 319–541, as configured in `configs/config.yaml`.
- The cutoff is 2021-11-01. Monthly surveillance labels use 2021-11 as the cutoff month.
- The RBD coordinates are an assumption in the config; the stated interval is supported by this [RBD description](https://pmc.ncbi.nlm.nih.gov/articles/PMC8415613/).
- Nextstrain `defaults/clades.tsv` is the primary defining-mutation source. Its `gene=clade` entries encode parent links, and changes are inherited along parent paths. Clade names are read from the downloaded display-name file. EVEscape files supply variant membership and first-observed month. UKHSA definitions are cross-check only: they are detection subsets, so absence is not evidence that a mutation is non-defining. Source formats, mapping, and the earlier `clades_who.tsv` 404 fallback are recorded in `data/raw/MANIFEST.md`.

## Holdout construction

- **Positive set:** all BA.1 RBD mutations in `data/raw/voc/voc_mutations.csv` (15 distinct mutation IDs), including recurrent mutations. Every positive has `label=1`.
- **Recurrent flag:** true when the mutation is also a Nextstrain defining RBD mutation of Alpha, Beta, Gamma, or Delta. N501Y is recurrent; the other 14 positives are not defining in those earlier variants.
- **Strict novelty audit:** a mutation is novel only when its EVEscape `first_observed_month` is on or after 2021-11 and it is not defining in the four earlier variants. Counts are 0 novel, 1 recurrent, and 14 early-observed nonrecurrent positives. The 14 remain holdout positives because the current task requires all BA.1 RBD mutations in the positive set; they are not classified as novel by the strict rule.
- **Negative set:** sample 15 mutations (1:1 with positives) with seed 42 from the pre-Omicron Bloom measured RBD substitution universe (`dms_binding.csv`), excluding every mutation marked Nextstrain-defining anywhere in the VOC table and all positives. These are benchmark controls based on absence from defining-mutation lists, not validated biological non-escape labels. “Not observed” or not listed as VOC-defining does not mean “not escape.”
- `data/processed/holdout_mutations.csv` has columns `mutation,label,recurrent`; class counts are 15 positive and 15 negative.

## Training construction: Option B

The Bloom antibody-escape source `data/raw/dms/bloom_escape_data.csv` was absent, and its official URL stalled during the prior attempt. Therefore this split uses **Option B**, not measured antibody-escape labels.

- **Positive set:** distinct RBD mutations marked Nextstrain-defining for Alpha, Beta, Gamma, or Delta and with EVEscape `first_observed_month < 2021-11`. Remove every holdout ID before writing the training set. One positive remains (E484K); N501Y is excluded because it is in holdout.
- **Negative set:** sample 10 measured RBD mutations per remaining positive, with seed 42, from the Bloom binding-effect mutation universe after excluding every ID that occurs anywhere in the VOC table and every holdout ID. Ten negatives were selected.
- `data/processed/train_mutations.csv` has columns `mutation,label`; class counts are 1 positive and 10 negative.
- `assert_no_overlap` was called on the final mutation IDs before writing. Train/holdout intersection is 0.

## Temporal and label caveats

- Bloom binding and expression measurements are pre-Omicron experimental features. They are not antibody-escape labels. No post-cutoff EVEscape occurrence, score, or feature was used in the training feature files.
- Option B's training labels are surveillance-defined mutation proxies, not experimentally measured escape labels. Also, defining the training negative pool as mutations absent from the complete VOC table consults a table containing post-cutoff BA.1 entries. This is a temporal leakage risk in label construction even though holdout IDs are removed and the mutation sets are disjoint. Do not interpret the resulting metrics as a clean prospective escape-label evaluation.
- The holdout negative rule is likewise based on non-membership in VOC defining lists; it does not establish experimental non-escape.
- A DMS measured on a pre-Omicron backbone may not transfer to Omicron backgrounds. ESM2 pretraining metadata identifies UniRef50/D 2021_04, before this cutoff, but sequence-database collection can still create temporal overlap risks. Report these limits with any evaluation.
- `data/raw/dms/bloom_escape_data.csv` is still missing, so a DMS antibody-escape evaluation is unavailable.

## Holdout positive audit

Earliest variant is the first membership row among Alpha, Beta, Gamma, Delta, and Omicron BA.1 in the VOC table (EVEscape membership when present). The month is the mutation's EVEscape first-observed month, not a variant-specific detection date. Recurrent means Nextstrain defining in one of Alpha/Beta/Gamma/Delta.

| Mutation | Earliest variant membership | First-observed month | Recurrent |
|---|---|---|---|
| E484A | Omicron BA.1 | 2020-05 | false |
| G339D | Omicron BA.1 | 2020-04 | false |
| G446S | Omicron BA.1 | 2020-05 | false |
| G496S | Omicron BA.1 | 2021-01 | false |
| K417N | Beta | 2020-05 | false |
| N440K | Omicron BA.1 | 2020-05 | false |
| N501Y | Alpha | 2020-06 | true |
| Q493R | Omicron BA.1 | 2020-06 | false |
| Q498R | Omicron BA.1 | 2021-03 | false |
| S371L | Omicron BA.1 | 2021-08 | false |
| S373P | Omicron BA.1 | 2020-09 | false |
| S375F | Omicron BA.1 | 2020-08 | false |
| S477N | Omicron BA.1 | 2020-05 | false |
| T478K | Delta | 2020-07 | false |
| Y505H | Omicron BA.1 | 2020-06 | false |

## Hard-negative holdout

scripts/make_hard_negatives.py --voc data/raw/voc/voc_mutations.csv copies the 15 standard BA.1 positives and their recurrent flags, then adds the available pre-cutoff EVEscape RBD memberships from Alpha/Beta/Gamma/Delta that are absent from the BA.1 positive set and training IDs. The source table supplies only two eligible controls, L452R and K417T; both are included (seed 42). The resulting data/processed/holdout_hard_mutations.csv has 15 positives and 2 negatives. These are hard non-BA.1 controls, not experimentally confirmed non-escape labels.

scripts/run_eval.py accepts --holdout and --out overrides. It uses the strict novelty rule from the VOC table; because this split has no strict-novel positives, the evaluator skips novel-only AUROC rather than treating every nonrecurrent positive as novel.
