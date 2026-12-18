"""Pre-download ESM2 weights (and fallback) so the demo runs fully offline."""
import esm  # fair-esm

if __name__ == "__main__":
    for name in ["esm2_t33_650M_UR50D", "esm2_t12_35M_UR50D"]:
        print("caching", name)
        getattr(esm.pretrained, name)()
