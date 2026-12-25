"""Step 14 - Compact the estimation output for the repository.

Drops the coefficients of the distance x volatility dummies and rounds to four significant digits. The files in results/
of the repository are this output (~/essay_data/results_repo/); the full-precision files are not touched.
"""
import glob
import json
import os
import shutil

OUT = os.path.expanduser("~/essay_data/results/")


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if not k.startswith("dv_") and k != "cov"}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return float(f"{x:.4g}") if isinstance(x, float) else x


NEW = os.path.expanduser("~/essay_data/results_repo/")
os.makedirs(NEW, exist_ok=True)
for f in glob.glob(OUT + "*"):
    b = os.path.basename(f)
    if f.endswith(".json") and "tmp" not in b and "run1" not in b and not b.startswith("diag") and "volume" not in b:
        json.dump(clean(json.load(open(f))), open(NEW + b, "w"), indent=1)
    elif f.endswith(".csv"):
        shutil.copy(f, NEW + b)
