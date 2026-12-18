"""Single place to fix and log all random seeds."""
import os
import random
import numpy as np


def set_seed(seed: int) -> int:
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass
    print(f"[seed] fixed seed={seed}")
    return seed
