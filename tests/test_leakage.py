import pytest
import pandas as pd
from src.med02.data.splits import assert_no_overlap, build_temporal_split, mutation_id


def test_no_overlap_passes():
    assert_no_overlap(["a", "b"], ["c"])


def test_overlap_raises():
    with pytest.raises(AssertionError):
        assert_no_overlap(["a", "b"], ["b"])


def test_holdout_mutations_never_appear_in_training_file(tmp_path):
    dms = pd.DataFrame({
        "mutation_id": ["A1V", "A2V", "A3V", "A4V"],
        "measurement_date": ["2021-01-01", "2021-02-01", "2021-12-01", "2021-12-01"],
        "escape_label": [1, 0, 1, 0],
    })
    vocs = pd.DataFrame({"mutation_id": ["A1V"], "date": ["2022-01-01"]})
    train, holdout = build_temporal_split(dms, vocs, "2021-11-01")
    train_path = tmp_path / "train.csv"
    holdout_path = tmp_path / "holdout.csv"
    train.to_csv(train_path, index=False)
    holdout.to_csv(holdout_path, index=False)
    train_ids = pd.read_csv(train_path).mutation_id
    holdout_ids = pd.read_csv(holdout_path).mutation_id
    assert set(train_ids).isdisjoint(set(holdout_ids))
    assert set(train_ids).isdisjoint({"A1V"})


def test_pos_ref_alt_creates_reference_number_alternate_id():
    frame = pd.DataFrame({"pos": [417], "ref": ["E"], "alt": ["N"]})
    assert mutation_id(frame).tolist() == ["E417N"]
