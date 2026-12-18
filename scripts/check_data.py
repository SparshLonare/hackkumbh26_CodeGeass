"""Sanity-check every configured input. Run this FIRST after downloading data:
python scripts/check_data.py"""
import _boot  # noqa: F401
from src.med02.data.tables import read_labeled_mutations, read_mutation_table, read_site_table
from src.med02.utils.backend_config import load_backend_config, resolve

cfg = load_backend_config()
print("rbd_range:", cfg["rbd_range"])


def exists(rel):
    p = resolve(cfg, rel)
    print(f"  [{'OK' if p.exists() else 'MISSING'}] {rel}")
    return p if p.exists() else None


print("\nReference / split files")
exists(cfg["reference"]["fasta"])
tr = exists(cfg["processed"]["train"])
ho = exists(cfg["processed"]["holdout"])
train_ids = holdout_ids = set()
if tr:
    d = read_labeled_mutations(tr)
    train_ids = set(d["mutation"])
    print("  train:", len(d), "rows; label counts:", d["label"].value_counts().to_dict(), "; sample:", d["mutation"].head(3).tolist())
if ho:
    d = read_labeled_mutations(ho)
    holdout_ids = set(d["mutation"])
    print("  holdout:", len(d), "rows; label counts:", d["label"].value_counts().to_dict(), "; sample:", d["mutation"].head(3).tolist())
    if "recurrent" in d.columns:
        print("  'recurrent' column found: novel-only metrics enabled")
if train_ids and holdout_ids:
    ov = train_ids & holdout_ids
    print("  LEAKAGE CHECK train∩holdout =", len(ov), "(must be 0)")

print("\nFeature tables")
for name in ("dms_binding", "dms_expression"):
    t = cfg["tables"][name]
    p = exists(t["path"])
    if p:
        s = read_mutation_table(p, t["value_col"], t.get("mutation_col"), t.get("filters"))
        print(f"    {len(s)} mutations; example ids: {list(s.index[:3])}; "
              f"covers {len(set(s.index) & (train_ids | holdout_ids))} of train+holdout ids")
t = cfg["tables"]["site_features"]
p = exists(t["path"])
if p:
    s = read_site_table(p, t["pos_col"], t["value_col"])
    print(f"    {len(s)} sites, pos range {s.index.min()}-{s.index.max()}")
exists(cfg["tables"]["receptor_expression"]["path"])
exists(cfg["tables"]["conservation_msa"]["path"])
print("\nIf a table is MISSING or a column name is wrong, edit configs/backend.yaml.")
