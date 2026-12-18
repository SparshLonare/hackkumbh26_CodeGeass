"""Load downloaded assay tables into tidy, mutation-keyed pandas frames."""
from __future__ import annotations

from pathlib import Path
import re
import zipfile
import re

import pandas as pd

_MUTATION = re.compile(r"^([A-Z])([0-9]+)([A-Z])$")


def _read_table(path: str | Path) -> pd.DataFrame:
    """Read CSV/TSV including the relevant TSV inside a downloaded ZIP."""
    path = Path(path)
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith((".tsv", ".csv"))]
            if not names:
                raise ValueError(f"No CSV/TSV member found in {path}")
            name = names[0]
            with zf.open(name) as stream:
                return pd.read_csv(stream, sep="\t" if name.lower().endswith(".tsv") else ",")
    return pd.read_csv(path, sep="\t" if path.suffix.lower() in {".tsv", ".txt"} else ",")


def _mutation_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Populate integer pos and amino-acid ref/alt fields from common schemas."""
    out = df.copy()
    lower = {str(c).lower(): c for c in out.columns}
    if not {"pos", "ref", "alt"}.issubset(lower):
        mutcol = next((lower[c] for c in ("mutation", "mutation_id", "aa_substitution", "substitution") if c in lower), None)
        if mutcol:
            parsed = out[mutcol].astype(str).str.extract(r"([A-Z])(\d+)([A-Z])", expand=True)
            out["ref"], out["pos"], out["alt"] = parsed[0], pd.to_numeric(parsed[1], errors="coerce"), parsed[2]
        else:
            aliases = {"pos": ("site", "position"), "ref": ("wildtype", "wt", "wild_type"), "alt": ("mutant", "mut", "mutation_aa")}
            for target, candidates in aliases.items():
                source = next((lower[c] for c in candidates if c in lower), None)
                if source:
                    out[target] = out[source]
    if not {"pos", "ref", "alt"}.issubset(out.columns):
        raise ValueError(f"Cannot identify mutation columns in: {list(df.columns)}")
    out["pos"] = pd.to_numeric(out.pos, errors="coerce")
    out["ref"] = out.ref.astype("string").str.upper()
    out["alt"] = out.alt.astype("string").str.upper()
    out = out[out.pos.notna() & out.ref.str.fullmatch("[A-Z]", na=False) & out.alt.str.fullmatch("[A-Z]", na=False)].copy()
    out["pos"] = out.pos.astype(int)
    return out


def _tidy_assay(df: pd.DataFrame, assay_candidates: dict[str, tuple[str, ...]], source: str) -> pd.DataFrame:
    out = _mutation_columns(df)
    id_cols = {"pos", "ref", "alt"}
    date_cols = [c for c in out.columns if c.lower() in {"date", "measurement_date", "publication_date", "era", "variant_era"}]
    meta = [c for c in date_cols if c not in id_cols]
    selected = []
    for assay, aliases in assay_candidates.items():
        col = next((c for c in out.columns if c.lower() in aliases), None)
        if col:
            selected.append((assay, col))
    if not selected:
        raise ValueError(f"No requested assay columns found in {source}: {list(out.columns)}")
    rows = []
    for assay, col in selected:
        frame = out[["pos", "ref", "alt", *meta, col]].rename(columns={col: "value"})
        frame["assay"] = assay
        frame["source"] = source
        rows.append(frame)
    result = pd.concat(rows, ignore_index=True)
    result["value"] = pd.to_numeric(result.value, errors="coerce")
    result = result.dropna(subset=["value"])
    result = result[["pos", "ref", "alt", "assay", "value", *meta, "source"]]
    return result.reset_index(drop=True)


def _report(frame: pd.DataFrame) -> pd.DataFrame:
    """Print the required quick inspection and return the tidy frame."""
    print(f"shape: {frame.shape}")
    print(frame.head())
    return frame


def load_dms_escape(path: str | Path) -> pd.DataFrame:
    """Load Bloom antibody escape values, keyed by pos/ref/alt and assay."""
    frame = _tidy_assay(_read_table(path), {"escape": ("escape", "escape_fraction", "escape_frac", "mut_escape"), "site_escape": ("site_total_escape",)}, "Bloom Lab antibody escape DMS")
    return _report(frame)


def load_dms_binding_expression(path: str | Path) -> pd.DataFrame:
    """Load Bloom ACE2-binding and RBD-expression mutational effects."""
    frame = _tidy_assay(_read_table(path), {"ace2_binding": ("ace2_bind", "ace2_binding", "bind", "bind_effect", "binding"), "expression": ("expr", "expression", "expression_effect")}, "Bloom Lab ACE2 binding/expression DMS")
    return _report(frame)


def load_evescape(path: str | Path) -> pd.DataFrame:
    """Load EVEscape archive tables containing mutation scores or DMS labels."""
    frame = _read_table(path)
    frame = _mutation_columns(frame)
    value_cols = [c for c in frame.columns if any(k in c.lower() for k in ("evescape", "escape", "score", "label"))]
    if not value_cols:
        raise ValueError(f"No score/label column found in {path}")
    result = frame[["pos", "ref", "alt", *value_cols]].melt(id_vars=["pos", "ref", "alt"], var_name="assay", value_name="value")
    result["source"] = "EVEscape"
    result["value"] = pd.to_numeric(result.value, errors="coerce")
    return _report(result.dropna(subset=["value"]).reset_index(drop=True))


def load_receptor_expression(path: str | Path) -> pd.DataFrame:
    """Load HPA/GTEx ACE2 and TMPRSS2 expression by tissue; nasal is not covered."""
    df = _read_table(path)
    gene_col = next((c for c in df.columns if c.lower() in {"gene name", "gene", "gene_name"}), None)
    tissue_col = next((c for c in df.columns if c.lower() in {"tissue", "analysed tissue", "analyzed tissue"}), None)
    value_col = next((c for c in df.columns if c.lower() in {"ntpm", "tpm"}), None)
    if not all((gene_col, tissue_col, value_col)):
        raise ValueError(f"Expected gene, tissue, and nTPM/TPM columns in {path}; found {list(df.columns)}")
    frame = df[df[gene_col].astype(str).str.upper().isin({"ACE2", "TMPRSS2"})].copy()
    frame = frame.rename(columns={gene_col: "gene", tissue_col: "tissue", value_col: "expression"})
    frame["organ"] = frame.tissue.astype(str).str.lower().map(
        lambda t: "lung" if "lung" in t else "gut" if any(x in t for x in ("intestine", "colon", "duodenum", "ileum", "jejunum")) else "liver" if "liver" in t else "cns" if any(x in t for x in ("brain", "cerebral", "cortex", "amygdala", "cerebellum", "midbrain")) else None
    )
    frame = frame.dropna(subset=["organ"])[["gene", "organ", "tissue", "expression"]]
    return _report(frame.reset_index(drop=True))


def load_vocs_mutations(path: str | Path) -> pd.DataFrame:
    """Load the provenance-rich VOC mutation CSV and print a compact report."""
    frame = pd.read_csv(path)
    required = {"mutation", "residue", "in_rbd", "variant", "is_defining", "first_observed_month", "source_name", "source_url", "in_nextstrain", "in_ukhsa", "in_evescape"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"VOC table missing columns: {sorted(missing)}")
    if frame.source_url.isna().any() or frame.source_url.astype(str).str.strip().eq("").any():
        raise ValueError("Every VOC mutation row must have a source_url")
    for column in ("in_rbd", "is_defining", "in_nextstrain", "in_ukhsa", "in_evescape"):
        frame[column] = frame[column].astype(str).str.lower().map({"true": True, "false": False})
        if frame[column].isna().any():
            raise ValueError(f"{column} must contain boolean values")
    return _report(frame)


def build_voc_mutation_table(source_dir: str | Path, rbd_range: tuple[int, int] = (319,  541)) -> pd.DataFrame:
    """Build VOC mutation rows using Nextstrain definitions and EVEscape membership.

    Nextstrain's clade TSV contributes defining nucleotide changes. They are
    inherited along the explicit parent-clade edges and translated against the
    downloaded Wuhan-Hu-1 genome. EVEscape contributes membership and first-seen
    month. UKHSA is only a cross-check flag; its detection subsets never define
    absence or primary mutation membership.
    """
    import yaml
    from Bio.Seq import Seq

    root = Path(source_dir)
    required_files = {
        "clades": root / "nextstrain_clades.tsv",
        "display": root / "nextstrain_clade_display_names.yml",
        "reference": root / "nextstrain_reference_genome.fasta",
        "evescape_membership": root / "evescape_spike_dist_one_scores_gisaid.csv",
        "evescape_months": root / "evescape_single_mutant_count_by_month.csv",
        "ukhsa": root / "ukhsa_variant_definitions.zip",
    }
    missing = [str(path) for path in required_files.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("Required downloaded VOC sources are missing: " + ", ".join(missing))

    clades = pd.read_csv(required_files["clades"], sep="\t").dropna(subset=["clade", "gene"])
    display = yaml.safe_load(required_files["display"].read_text(encoding="utf-8"))
    fasta = required_files["reference"].read_text(encoding="utf-8").splitlines()
    genome = "".join(line.strip() for line in fasta if line and not line.startswith(">" )).upper()
    if not genome:
        raise ValueError("Downloaded Nextstrain reference genome FASTA has no sequence")
    clade_url = "https://github.com/nextstrain/ncov/blob/master/defaults/clades.tsv"
    evescape_url = "https://github.com/OATML-Markslab/EVEscape/blob/main/results/summaries_with_gisaid/spike_dist_one_scores_gisaid.csv"
    evescape_month_url = "https://github.com/OATML-Markslab/EVEscape/blob/main/data/gisaid/single_mutant_count_by_month.csv"
    reference_url = "https://www.ncbi.nlm.nih.gov/nuccore/NC_045512.2"
    parent_rows = clades[clades.gene.astype(str).str.lower().eq("clade")]
    parent = dict(zip(parent_rows.clade.astype(str), parent_rows.site.astype(str)))
    # This mapping is parsed from the downloaded Nextstrain display-name file.
    # Some display names (e.g. Delta) occur on descendant clades too. Choose
    # the highest matching clade in the parent graph as that variant's stem.
    def is_descendant_of(candidate: str, ancestor: str) -> bool:
        node = parent.get(candidate)
        while node:
            if node == ancestor:
                return True
            node = parent.get(node)
        return False

    target_clades = {}
    for variant, token in (("Alpha", "alpha"), ("Beta", "beta"), ("Gamma", "gamma"), ("Delta", "delta"), ("Omicron BA.1", "ba.1")):
        matches = [str(clade) for clade, name in display.items() if token in str(name).lower()]
        roots = [candidate for candidate in matches if not any(is_descendant_of(candidate, other) for other in matches if other != candidate)]
        if len(roots) != 1:
            raise ValueError(f"Could not resolve one Nextstrain stem clade for {variant}; matching={matches}, stems={roots}")
        target_clades[variant] = roots[0]
    nuc_rows = clades[clades.gene.astype(str).str.lower().eq("nuc")]
    own_nuc = {}
    for clade, group in nuc_rows.groupby(nuc_rows.clade.astype(str)):
        own_nuc[clade] = [(int(row.site), str(row.alt).upper()) for row in group.itertuples()]

    def lineage(clade: str) -> list[str]:
        path, seen, node = [], set(), clade
        while node and node not in seen:
            seen.add(node)
            path.append(node)
            node = parent.get(node)
        if node in seen:
            raise ValueError(f"Cycle in downloaded Nextstrain clade parent links at {node}")
        return list(reversed(path))

    # Wuhan-Hu-1 spike coding sequence coordinates are the NCBI RefSeq feature
    # NC_045512.2:21563..25384; translated codons use one-based protein positions.
    spike_start, spike_end = 21563, 25384
    reference_spike = genome[spike_start - 1:spike_end]
    wt_protein = str(Seq(reference_spike).translate())
    nextstrain_mutations: dict[str, set[str]] = {}
    for variant, clade in target_clades.items():
        mutated = list(genome)
        chain = lineage(clade)
        for node in chain:
            for site, alt in own_nuc.get(node, []):
                mutated[site - 1] = alt
        protein = str(Seq("".join(mutated)[spike_start - 1:spike_end]).translate())
        muts = set()
        for i, (ref, alt) in enumerate(zip(wt_protein, protein), start=1):
            if ref != alt and ref != "*" and alt != "*":
                muts.add(f"{ref}{i}{alt}")
        nextstrain_mutations[variant] = muts

    # UKHSA detection-subset cross-check. We read only the files declared by
    # their who-label; no mutations are added from this source.
    import zipfile
    import re
    uksha_mutations = {variant: set() for variant in target_clades}
    uksha_sources = {variant: {} for variant in target_clades}
    with zipfile.ZipFile(required_files["ukhsa"]) as zf:
        for member in zf.namelist():
            if not member.lower().endswith((".yml", ".yaml")):
                continue
            doc = yaml.safe_load(zf.read(member)) or {}
            label = str(doc.get("who-label", "")).lower()
            lineages = {str(v) for item in (doc.get("belongs-to-lineage") or []) if isinstance(item, dict) for v in item.values()}
            alt_names = {str(v).lower() for v in (doc.get("alternate-names") or [])}
            variant = next((v for v, l in (("Alpha", "B.1.1.7"), ("Beta", "B.1.351"), ("Gamma", "P.1"), ("Delta", "B.1.617.2")) if label == v.lower() and l in lineages), None)
            if label == "omicron" and ("BA.1" in lineages or "ba.1" in alt_names or doc.get("phe-label") == "VOC-21NOV-01"):
                variant = "Omicron BA.1"
            if not variant:
                continue
            # ZIP members begin at `variant_definitions-main/`; strip that
            # archive root so the resulting GitHub URL points to the actual
            # repository path rather than a nonexistent nested directory.
            source_path = member.split("variant_definitions-main/", 1)[-1]
            source_url = f"https://github.com/ukhsa-collaboration/variant_definitions/blob/main/{source_path}"
            def walk(value):
                if isinstance(value, dict):
                    if value.get("gene") == "S" and value.get("amino-acid-change"):
                        yield str(value["amino-acid-change"])
                    for child in value.values():
                        yield from walk(child)
                elif isinstance(value, list):
                    for child in value:
                        yield from walk(child)
            for mutation in walk(doc):
                uksha_mutations[variant].add(mutation)
                uksha_sources[variant][mutation] = source_url

    ev = pd.read_csv(required_files["evescape_membership"])
    month_counts = pd.read_csv(required_files["evescape_months"])
    month_columns = [c for c in month_counts.columns if re.fullmatch(r"\d{4}-\d{2}", str(c))]
    first_month = {}
    for _, row in month_counts.iterrows():
        mutation = str(row["mutation"])
        observed = [month for month in month_columns if pd.notna(row[month]) and float(row[month]) > 0]
        if observed:
            first_month[mutation] = min(observed)
    ev_variant_cols = {"B.1.1.7": "Alpha", "B.1.351": "Beta", "P.1": "Gamma", "B.1.617.2": "Delta", "BA.1": "Omicron BA.1"}
    ev_membership = {variant: set() for variant in target_clades}
    ev_first = {}
    for _, row in ev.iterrows():
        mutation = str(row["mutation"]).strip()
        ev_first[mutation] = first_month.get(mutation, str(row["first_seen"]) if pd.notna(row["first_seen"]) else "")
        for col, variant in ev_variant_cols.items():
            if col in ev.columns and str(row[col]).lower() in {"true", "1"}:
                ev_membership[variant].add(mutation)

    rbd_start, rbd_end = map(int, rbd_range)
    rows = []
    for variant in target_clades:
        all_mutations = nextstrain_mutations[variant] | ev_membership[variant]
        for mutation in sorted(all_mutations, key=lambda m: (int(re.search(r"\d+", m).group()), m)):
            residue = int(re.search(r"\d+", mutation).group())
            in_ns = mutation in nextstrain_mutations[variant]
            in_ev = mutation in ev_membership[variant]
            in_uk = mutation in uksha_mutations[variant]
            source_names, source_urls = [], []
            if in_ns:
                source_names.append("Nextstrain inherited clade definition")
                source_urls.extend((clade_url, reference_url))
            if in_ev:
                source_names.append("EVEscape GISAID variant membership")
                source_urls.append(evescape_url)
            if ev_first.get(mutation):
                source_names.append("EVEscape month-level first occurrence")
                source_urls.append(evescape_month_url)
            if in_uk:
                source_names.append("UKHSA cross-check only")
                source_urls.append(uksha_sources[variant][mutation])
            rows.append({
                "mutation": mutation,
                "residue": residue,
                "in_rbd": rbd_start <= residue <= rbd_end,
                "variant": variant,
                "is_defining": in_ns,
                "first_observed_month": ev_first.get(mutation, ""),
                "source_name": "; ".join(dict.fromkeys(source_names)),
                "source_url": "; ".join(dict.fromkeys(source_urls)),
                "in_nextstrain": in_ns,
                "in_ukhsa": in_uk,
                "in_evescape": in_ev,
            })
    result = pd.DataFrame(rows).drop_duplicates(["mutation", "variant"]).sort_values(["variant", "residue", "mutation"]).reset_index(drop=True)
    return result


def build_voc_discrepancies(source_dir: str | Path, table: pd.DataFrame) -> pd.DataFrame:
    """Report variant membership and EVEscape month disagreements across sources."""
    root = Path(source_dir)
    ev = pd.read_csv(root / "evescape_spike_dist_one_scores_gisaid.csv")
    counts = pd.read_csv(root / "evescape_single_mutant_count_by_month.csv")
    months = [c for c in counts.columns if re.fullmatch(r"\d{4}-\d{2}", str(c))]
    count_first = {}
    for _, row in counts.iterrows():
        present = [month for month in months if pd.notna(row[month]) and float(row[month]) > 0]
        if present:
            count_first[str(row["mutation"])] = min(present)
    colmap = {"Alpha": "B.1.1.7", "Beta": "B.1.351", "Gamma": "P.1", "Delta": "B.1.617.2", "Omicron BA.1": "BA.1"}
    ev_by_mut = ev.set_index("mutation")
    discrepancy_rows = []
    for row in table.itertuples(index=False):
        source_row = ev_by_mut.loc[row.mutation] if row.mutation in ev_by_mut.index else None
        if isinstance(source_row, pd.DataFrame):
            source_row = source_row.iloc[0]
        ev_flag = False if source_row is None else str(source_row[colmap[row.variant]]).lower() in {"true", "1"}
        ev_month = count_first.get(row.mutation, "")
        score_month = "" if source_row is None or pd.isna(source_row.get("first_seen", None)) else str(source_row.get("first_seen"))
        reasons = []
        if bool(row.in_nextstrain) != ev_flag:
            reasons.append("Nextstrain/EVEscape variant membership")
        if bool(row.in_ukhsa) != bool(row.in_nextstrain):
            reasons.append("UKHSA detection-subset vs Nextstrain membership")
        if ev_month and score_month and ev_month != score_month:
            reasons.append("EVEscape monthly-count vs score first_seen month")
        if reasons:
            discrepancy_rows.append({
                "mutation": row.mutation,
                "variant": row.variant,
                "nextstrain_membership": bool(row.in_nextstrain),
                "evescape_membership": ev_flag,
                "ukhsa_membership": bool(row.in_ukhsa),
                "first_observed_month_counts": ev_month,
                "first_observed_month_score": score_month,
                "disagreement": "; ".join(reasons),
            })
    return pd.DataFrame(discrepancy_rows, columns=["mutation", "variant", "nextstrain_membership", "evescape_membership", "ukhsa_membership", "first_observed_month_counts", "first_observed_month_score", "disagreement"])
