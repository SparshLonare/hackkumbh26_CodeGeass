"""Download the pinned public datasets used by the MED-02 data layer."""
from __future__ import annotations

import hashlib
import argparse
from pathlib import Path
import sys
import zipfile

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.med02.utils.config import load_config


SOURCES = [
    ("dms/bloom_escape_data.csv", "https://media.githubusercontent.com/media/jbloomlab/SARS2_RBD_Ab_escape_maps/main/processed_data/escape_data.csv", "Bloom Lab SARS2_RBD_Ab_escape_maps, processed_data/escape_data.csv"),
    ("dms/bloom_single_mut_effects.csv", "https://media.githubusercontent.com/media/jbloomlab/SARS-CoV-2-RBD_DMS/master/results/single_mut_effects/single_mut_effects.csv", "Bloom Lab SARS-CoV-2-RBD_DMS, results/single_mut_effects/single_mut_effects.csv"),
    ("evescape/escape_dms_data_20220109.zip", "https://marks.hms.harvard.edu/evescape/escape_dms_data_20220109.zip", "Official OATML-Markslab EVEscape validation data archive"),
    ("expression/rna_tissue_consensus.tsv.zip", "https://www.proteinatlas.org/download/tsv/rna_tissue_consensus.tsv.zip", "Human Protein Atlas v26.0 / GTEx v10 consensus tissue RNA table"),
    ("reference/spike_reference.fasta", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=protein&id=YP_009724390.1&rettype=fasta&retmode=text", "NCBI RefSeq Wuhan-Hu-1 spike protein YP_009724390.1"),
]

VOC_SOURCES = [
    ("voc/ukhsa_variant_definitions.zip", "https://github.com/ukhsa-collaboration/variant_definitions/archive/refs/heads/main.zip", "UKHSA open variant defining-mutation YAML definitions"),
    ("voc/who_voc_designation_dates.pdf", "https://cdn.who.int/media/docs/default-source/medicines/regulatory-updates/covid-19/35th-who-regulatory-update-on-covid-19_06jun2021.pdf", "WHO table of Alpha/Beta/Gamma/Delta VOC designation dates"),
    ("voc/who_omicron_designation.html", "https://www.who.int/news/item/26-11-2021-classification-of-omicron-%28b.1.1.529%29-sars-cov-2-variant-of-concern/", "WHO Omicron designation statement, 26 November 2021"),
    ("voc/evescape_single_mutant_count_by_month.csv", "https://raw.githubusercontent.com/OATML-Markslab/EVEscape/main/data/gisaid/single_mutant_count_by_month.csv", "EVEscape monthly GISAID single-mutant counts"),
    ("voc/evescape_spike_dist_one_scores_gisaid.csv", "https://raw.githubusercontent.com/OATML-Markslab/EVEscape/main/results/summaries_with_gisaid/spike_dist_one_scores_gisaid.csv", "EVEscape GISAID spike strain scores"),
    ("voc/nextstrain_clades.tsv", "https://raw.githubusercontent.com/nextstrain/ncov/master/defaults/clades.tsv", "Nextstrain clade-defining mutations"),
    ("voc/nextstrain_clade_display_names.yml", "https://raw.githubusercontent.com/nextstrain/ncov/master/defaults/clade_display_names.yml", "Nextstrain clade to displayed WHO/variant names mapping"),
    ("voc/nextstrain_reference_genome.fasta", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=nuccore&id=NC_045512.2&rettype=fasta&retmode=text", "NCBI RefSeq Wuhan-Hu-1 genome for translating Nextstrain nucleotide clade markers"),
]


def download(url: str, dest: Path) -> tuple[int, str]:
    """Stream URL to dest and return byte count and SHA-256."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    digest = hashlib.sha256()
    size = 0
    try:
        with requests.get(url, stream=True, timeout=(20, 90)) as response:
            response.raise_for_status()
            with tmp.open("wb") as out:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        out.write(chunk)
                        digest.update(chunk)
                        size += len(chunk)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    if size == 0:
        tmp.unlink(missing_ok=True)
        raise IOError(f"Empty response from {url}")
    tmp.replace(dest)
    return size, digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voc-only", action="store_true", help="download VOC provenance sources and build voc_mutations.csv")
    parser.add_argument("--dms-only", action="store_true", help="download the approved Bloom DMS source tables only")
    args = parser.parse_args()
    if args.voc_only and args.dms_only:
        parser.error("--voc-only and --dms-only cannot be combined")
    raw = ROOT / "data/raw"
    manifest_rows = []
    selected_sources = VOC_SOURCES if args.voc_only else SOURCES[:2] if args.dms_only else SOURCES + VOC_SOURCES
    for relative, url, source in selected_sources:
        target = raw / relative
        if target.is_file():
            size = target.stat().st_size
            checksum = hashlib.sha256(target.read_bytes()).hexdigest()
            print(f"Using downloaded {relative}")
        else:
            print(f"Downloading {relative} from {url}")
            size, checksum = download(url, target)
        manifest_rows.append((relative.replace("\\", "/"), size, checksum, source, url))
        if target.suffix == ".zip":
            with zipfile.ZipFile(target) as archive:
                bad = archive.testzip()
                if bad:
                    raise IOError(f"Corrupt member {bad} in {target}")
                base = target.parent.resolve()
                if any(not (base / member.filename).resolve().is_relative_to(base) for member in archive.infolist()):
                    raise IOError(f"Unsafe archive path in {target}")
                if not all((target.parent / member.filename).is_file() for member in archive.infolist() if not member.is_dir()):
                    archive.extractall(target.parent)
    if args.voc_only:
        from src.med02.data.loaders import build_voc_discrepancies, build_voc_mutation_table
        from src.med02.utils.config import load_config

        config = load_config()
        frame = build_voc_mutation_table(raw / "voc", tuple(config["rbd_range"]))
        out = raw / "voc/voc_mutations.csv"
        frame.to_csv(out, index=False)
        discrepancy = build_voc_discrepancies(raw / "voc", frame)
        discrepancy_path = ROOT / config["paths"]["processed_dir"] / "voc_discrepancies.csv"
        discrepancy_path.parent.mkdir(parents=True, exist_ok=True)
        discrepancy.to_csv(discrepancy_path, index=False)
        counts = frame.groupby("variant").size().to_dict()
        rbd = frame[frame.in_rbd]
        omicron = rbd[ rbd.variant.eq("Omicron BA.1") & rbd.in_evescape ]
        print(f"VOC rows: {len(frame)}; row counts per variant: {counts}")
        print(f"RBD-only rows per variant: {rbd.groupby('variant').size().to_dict()}")
        cutoff_month = str(config["temporal_split"]["cutoff_date"])[:7]
        precutoff = set(rbd.loc[rbd.variant.isin({"Alpha", "Beta", "Gamma", "Delta"}) & rbd.is_defining, "mutation"])
        omicron_ids = set(omicron.mutation)
        recurrent = {m for m in omicron_ids if m in precutoff}
        novel = {m for m in omicron_ids if m not in precutoff and str(omicron.loc[omicron.mutation.eq(m), "first_observed_month"].iloc[0]) >= cutoff_month}
        print(f"Omicron BA.1 RBD observed positives: {len(omicron_ids)}; novel after cutoff: {len(novel)}; recurrent: {len(recurrent)}")
        print(f"Wrote discrepancy report: {discrepancy_path} ({len(discrepancy)} rows)")
        out_size = out.stat().st_size
        out_hash = hashlib.sha256(out.read_bytes()).hexdigest()
        manifest_rows.append(("voc/voc_mutations.csv", out_size, out_hash, "Derived from downloaded Nextstrain and EVEscape source files; UKHSA is cross-check only", "—"))
    manifest = ROOT / "data/raw/MANIFEST.md"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Raw data manifest", "", "SHA-256 checksums are for the downloaded archive/file. ZIP archives are also extracted beside the archive; extracted files are listed below with their size and checksum.", "", "## VOC provenance and schema notes", "", "- The earlier `defaults/clades_who.tsv` URL returned HTTP 404. The fallback is the downloaded official Nextstrain `defaults/clades.tsv`; `nextstrain_clade_display_names.yml` was also downloaded to map labels. The TSV header is `clade`, `gene`, `site`, `alt` (tab-delimited). Rows with `gene=clade` identify a parent clade; mutation rows describe changes at that clade, not a cumulative list, so the build accumulates mutations through all parent links.", "- The mapping is read from downloaded `clade_display_names.yml`: 20I=Alpha, 20H=Beta, 20J=Gamma, 21A=Delta, 21K=BA.1. Delta descendants 21I and 21J also have Delta in their display names; the builder follows the parent links and selects their highest matching stem, 21A. The downloaded WHO 35th regulatory update also maps 20I/20H/20J/21A to Alpha/Beta/Gamma/Delta.", "- Nextstrain mutations are nucleotide changes (`gene=nuc`); the builder applies the inherited changes to the downloaded NC_045512.2 genome and translates the spike CDS before writing amino-acid mutations. `is_defining` and `in_nextstrain` mean the resulting AA change is present on that inherited Nextstrain clade path. `in_evescape` is EVEscape lineage membership. `in_ukhsa` is a cross-check only; UKHSA files are detection subsets, so absence is not treated as non-defining.", "- EVEscape `first_observed_month` is the earliest month with a nonzero count in `single_mutant_count_by_month.csv`; it is compared with the score file's `first_seen` value in `data/processed/voc_discrepancies.csv`.", "- `configs/config.yaml` sets `rbd_range: [319, 541]`, an inclusive Wuhan-Hu-1 spike residue assumption. The RBD coordinate citation and rationale are in SPLIT.md.", "- The generated CSV columns are `mutation,residue,in_rbd,variant,is_defining,first_observed_month,source_name,source_url,in_nextstrain,in_ukhsa,in_evescape`. `source_url` contains the exact downloaded source links used for each row; row membership disagreements are written to `data/processed/voc_discrepancies.csv`.", "", "| File | Size (bytes) | SHA-256 | Source | URL |", "|---|---:|---|---|---|"]
    for path, size, checksum, source, url in manifest_rows:
        lines.append(f"| `{path}` | {size} | `{checksum}` | {source} | [{url}]({url}) |")
    for relative, _, _ in selected_sources:
        target = raw / relative
        if target.suffix == ".zip":
            with zipfile.ZipFile(target) as archive:
                for member in archive.infolist():
                    if member.is_dir():
                        continue
                    content = (target.parent / member.filename).read_bytes()
                    lines.append(f"| `{(Path(relative).parent / member.filename).as_posix()}` | {len(content)} | `{hashlib.sha256(content).hexdigest()}` | Extracted from `{relative}` | — |")
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote manifest: {manifest}")


if __name__ == "__main__":
    main()
