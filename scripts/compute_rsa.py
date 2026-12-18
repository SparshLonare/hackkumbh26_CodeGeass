"""Per-residue relative solvent accessibility from a PDB file (isolated chain).
Usage: python scripts/compute_rsa.py --pdb data/raw/structure/6m0j.pdb --chain E --out data/raw/structure/site_rsa.csv
Chain ID for the RBD depends on the PDB entry: check the file. Residue numbers must match spike numbering."""
import argparse
import csv
from Bio.PDB import PDBParser, ShrakeRupley
from Bio.SeqUtils import seq1

# Approximate theoretical max accessible surface area (A^2) per residue (Tien et al. 2013)
MAX_ASA = dict(A=129, R=274, N=195, D=193, C=167, Q=225, E=223, G=104, H=224, I=197,
               L=201, K=236, M=224, F=240, P=159, S=155, T=172, W=285, Y=263, V=174)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdb", required=True)
    ap.add_argument("--chain", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    s = PDBParser(QUIET=True).get_structure("x", a.pdb)
    chain = s[0][a.chain]
    ShrakeRupley().compute(chain, level="R")
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pos", "aa", "rsa"])
        for res in chain:
            if res.id[0] != " ":
                continue
            aa = seq1(res.resname.capitalize())
            if aa in MAX_ASA:
                w.writerow([res.id[1], aa, min(1.0, res.sasa / MAX_ASA[aa])])
    print("wrote", a.out)
