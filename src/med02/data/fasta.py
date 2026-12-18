"""FASTA ingestion: parse, (translate), align to reference, call mutations.

Must be generic: judges upload an UNSEEN mutant FASTA on stage.
Handles protein or DNA input, multi-record files, gaps/ambiguous residues.
"""
from __future__ import annotations
from dataclasses import dataclass
from io import StringIO
from typing import List, Tuple
from Bio import SeqIO
from Bio.Align import PairwiseAligner
from Bio.Seq import Seq


@dataclass(frozen=True)
class Mutation:
    pos: int      # 1-based position in the reference numbering
    ref: str
    alt: str

    def __str__(self) -> str:
        return f"{self.ref}{self.pos}{self.alt}"


def _is_dna(s: str) -> bool:
    return len(s) > 0 and set(s.upper()) <= set("ACGTUN-")


def parse_fasta_text(text: str) -> List[Tuple[str, str]]:
    """Return [(record_id, sequence_string)]."""
    recs = []
    for r in SeqIO.parse(StringIO(text), "fasta"):
        recs.append((r.id, str(r.seq).replace("-", "").upper()))
    return recs


def to_protein(seq: str) -> str:
    """Translate DNA (frame 0) to protein; pass protein through."""
    if _is_dna(seq):
        trimmed = seq[: len(seq) - (len(seq) % 3)]
        return str(Seq(trimmed.replace("U", "T")).translate(to_stop=False)).rstrip("*")
    return seq


def make_aligner() -> PairwiseAligner:
    a = PairwiseAligner()
    a.mode = "global"
    a.match_score = 2
    a.mismatch_score = -1
    a.open_gap_score = -4
    a.extend_gap_score = -0.5
    a.end_gap_score = 0  # free end gaps: query may be a fragment of the reference
    return a


def call_mutations(ref: str, query: str, ref_start: int = 1) -> Tuple[List[Mutation], List[str]]:
    """Align protein `query` to protein `ref`; return (substitutions, indel notes).

    ref_start: reference residue number of ref[0] (e.g. 319 if ref is the RBD only).
    """
    aln = make_aligner().align(ref, query)[0]
    ref_blocks, qry_blocks = aln.aligned
    muts: List[Mutation] = []
    indels: List[str] = []
    prev_re = prev_qe = None
    for (rs, re_), (qs, qe) in zip(ref_blocks, qry_blocks):
        if prev_re is not None:
            if rs > prev_re:
                indels.append(f"del {ref_start + prev_re}-{ref_start + rs - 1}")
            if qs > prev_qe:
                indels.append(f"ins after {ref_start + prev_re - 1} ({qs - prev_qe} aa)")
        for k in range(re_ - rs):
            r, q = ref[rs + k], query[qs + k]
            if r != q and q not in "X*":
                muts.append(Mutation(pos=ref_start + rs + k, ref=r, alt=q))
        prev_re, prev_qe = re_, qe
    return muts, indels


def mutations_from_fasta(text: str, ref: str, ref_start: int = 1) -> dict:
    """{record_id: {"mutations": [...], "indels": [...]}} for every record."""
    out = {}
    for rid, seq in parse_fasta_text(text):
        prot = to_protein(seq)
        muts, indels = call_mutations(ref, prot, ref_start)
        out[rid] = {"mutations": muts, "indels": indels}
    return out
