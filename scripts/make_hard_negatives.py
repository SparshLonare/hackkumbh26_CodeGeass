"""Build a deterministic hard-negative holdout from the downloaded VOC table.

Hard negatives are pre-cutoff EVEscape RBD memberships of Alpha/Beta/Gamma/
Delta that are absent from the BA.1 positive set and training IDs. They are
non-BA.1 controls, not experimentally validated non-escape mutations.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

import _boot  # noqa: F401
from src.med02.data.splits import assert_no_overlap


ROOT = Path(__file__).resolve().parents[1]
OLD_VARIANTS = {"Alpha", "Beta", "Gamma", "Delta"}


def _bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().isin({"1", "true", "yes"})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voc", required=True, help="source-provenanced VOC mutation CSV")
    parser.add_argument("--train", default="data/processed/train_mutations.csv")
    parser.add_argument("--holdout", default="data/processed/holdout_mutations.csv")
    parser.add_argument("--out", default="data/processed/holdout_hard_mutations.csv")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cutoff", default="2021-11-01")
    args = parser.parse_args()

    voc = pd.read_csv(args.voc)
    required = {"mutation", "variant", "in_rbd", "in_evescape", "first_observed_month"}
    missing = required - set(voc.columns)
    if missing:
        raise ValueError(f"VOC table is missing required columns: {sorted(missing)}")

    holdout = pd.read_csv(args.holdout)
    train = pd.read_csv(args.train)
    if not {"mutation", "label"}.issubset(holdout.columns):
        raise ValueError("base holdout must contain mutation,label columns")
    positives = holdout.loc[pd.to_numeric(holdout.label, errors="raise").eq(1)].copy()
    if positives.empty:
        raise ValueError("base holdout contains no positive mutations")

    # Use only recorded older-variant memberships observed before the cutoff.
    # These labels define a hard non-BA.1 contrast set, not biological escape.
    rbd = _bool(voc["in_rbd"])
    evescape = _bool(voc["in_evescape"])
    cutoff_month = args.cutoff[:7]
    old_rows = voc.loc[
        voc.variant.isin(OLD_VARIANTS)
        & rbd
        & evescape
        & voc.first_observed_month.notna()
        & (voc.first_observed_month.astype(str) < cutoff_month)
    ]
    base_positive_ids = set(positives.mutation.astype(str))
    train_ids = set(train.mutation.astype(str))
    base_holdout_ids = set(holdout.mutation.astype(str))
    candidate_ids = (
        set(old_rows.mutation.astype(str))
        - base_positive_ids
        - train_ids
        - base_holdout_ids
    )
    candidate_pool = sorted(candidate_ids)
    if not candidate_pool:
        raise ValueError("No eligible pre-cutoff non-BA.1 VOC membership controls remain")

    n_negative = min(len(positives), len(candidate_pool))
    selected = (
        pd.Series(candidate_pool, dtype="string")
        .sample(n=n_negative, random_state=args.seed)
        .astype(str)
        .tolist()
    )

    positive_rows = pd.DataFrame(
        {
            "mutation": positives.mutation.astype(str),
            "label": 1,
            "recurrent": (
                positives["recurrent"].map(lambda x: str(x).strip().lower() in {"1", "true", "yes"})
                if "recurrent" in positives
                else False
            ),
        }
    )
    negative_rows = pd.DataFrame(
        {"mutation": selected, "label": 0, "recurrent": False}
    )
    result = pd.concat([positive_rows, negative_rows], ignore_index=True)
    result = result.drop_duplicates("mutation").sort_values(
        ["label", "mutation"], ascending=[False, True]
    ).reset_index(drop=True)

    assert_no_overlap(train_ids, result.mutation)
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(out_path, index=False)

    print(
        f"Hard-negative pool: {len(candidate_pool)} pre-cutoff older-VOC RBD "
        f"memberships; selected {len(negative_rows)} with seed={args.seed}"
    )
    print("Hard-negative IDs:", ", ".join(selected))
    print("Class counts:", result.label.value_counts().sort_index().to_dict())
    print("Train/holdout intersection:", len(train_ids & set(result.mutation)))
    print("Columns:", ",".join(result.columns))
    print("Wrote:", out_path)


if __name__ == "__main__":
    main()
