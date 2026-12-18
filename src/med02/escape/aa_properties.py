"""Amino-acid property tables used for substitution dissimilarity features."""
from __future__ import annotations
from Bio.Align import substitution_matrices

_B = substitution_matrices.load("BLOSUM62")

# Kyte-Doolittle hydropathy
HYDRO = dict(A=1.8, R=-4.5, N=-3.5, D=-3.5, C=2.5, Q=-3.5, E=-3.5, G=-0.4, H=-3.2, I=4.5,
             L=3.8, K=-3.9, M=1.9, F=2.8, P=-1.6, S=-0.8, T=-0.7, W=-0.9, Y=-1.3, V=4.2)
# Residue volume (cubic angstrom, Zamyatnin)
VOLUME = dict(A=88.6, R=173.4, N=114.1, D=111.1, C=108.5, Q=143.8, E=138.4, G=60.1, H=153.2,
              I=166.7, L=166.7, K=168.6, M=162.9, F=189.9, P=112.7, S=89.0, T=116.1, W=227.8,
              Y=193.6, V=140.0)


def blosum(a: str, b: str) -> float:
    return float(_B[a][b])


def d_hydro(a: str, b: str) -> float:
    return abs(HYDRO[a] - HYDRO[b])


def d_vol(a: str, b: str) -> float:
    return abs(VOLUME[a] - VOLUME[b])
