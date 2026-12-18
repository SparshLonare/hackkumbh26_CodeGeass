"""Build the temporal split from curated raw CSVs into data/processed/."""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.med02.data.splits import assert_no_overlap, build_temporal_split
from src.med02.utils.config import load_config


def main() -> None:
    config = load_config()
    raw = ROOT / config["paths"]["dms_dir"]
    processed = ROOT / config["paths"]["processed_dir"]
    dms_path = raw / "dms_escape.csv"
    voc_path = ROOT / "data/raw/voc/voc_mutations.csv"
    missing = [str(p) for p in (dms_path, voc_path) if not p.is_file()]
    if missing:
        raise FileNotFoundError("Required curated split inputs are missing: " + ", ".join(missing))
    voc = pd.read_csv(voc_path)
    cutoff_month = str(config["temporal_split"]["cutoff_date"])[:7]
    rbd = voc[voc.in_rbd.astype(bool)]
    predefining = set(rbd.loc[rbd.variant.isin({"Alpha", "Beta", "Gamma", "Delta"}) & rbd.is_defining.astype(bool), "mutation"])
    ba1 = rbd[(rbd.variant == "Omicron BA.1") & rbd.in_evescape.astype(bool)].copy()
    recurrent = ba1[ba1.mutation.isin(predefining)].copy()
    novel = ba1[(~ba1.mutation.isin(predefining)) & (ba1.first_observed_month.astype(str) >= cutoff_month)].copy()
    voc_positive = pd.concat([novel.assign(positive_status="novel"), recurrent.assign(positive_status="recurrent")], ignore_index=True)
    voc_positive = voc_positive.rename(columns={"mutation": "mutation_id"})
    voc_positive["label"] = 1
    train, holdout = build_temporal_split(
        pd.read_csv(dms_path), voc_positive, config["temporal_split"]["cutoff_date"]
    )
    assert_no_overlap(train.mutation_id, holdout.mutation_id)
    processed.mkdir(parents=True, exist_ok=True)
    train.to_csv(processed / "train.csv", index=False)
    holdout.to_csv(processed / "holdout.csv", index=False)
    print(f"Cutoff (exclusive for train): {config['temporal_split']['cutoff_date']}")
    for name, frame in (("train", train), ("holdout", holdout)):
        counts = frame.label.value_counts().sort_index().to_dict()
        print(f"{name}: {len(frame)} rows; class counts {counts}")
    holdout_pos = holdout[holdout.label == 1]
    print(f"novel positives: {(holdout_pos.get('positive_status', pd.Series(dtype=str)) == 'novel').sum()}")
    print(f"recurrent positives: {(holdout_pos.get('positive_status', pd.Series(dtype=str)) == 'recurrent').sum()}")
    print(f"negatives: {(holdout.label == 0).sum()}")
    print("Negative sampling: all post-cutoff DMS rows with escape_label=0; no sequence-unobserved mutations are treated as negatives.")
    print(f"Wrote {processed / 'train.csv'} and {processed / 'holdout.csv'}")


if __name__ == "__main__":
    main()
