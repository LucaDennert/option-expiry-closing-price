"""Step 14 - Compact the estimation output for the repository.

Drops the coefficients of the distance x volatility dummies and rounds to four significant digits. The files in results/
are the output of this step.
"""
import glob
import json
import os

OUT = os.path.expanduser("~/essay_data/results/")


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if not k.startswith("dv_") and k != "cov"}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return float(f"{x:.4g}") if isinstance(x, float) else x


for f in glob.glob(OUT + "*.json"):
    if "tmp" not in f and "run1" not in f:
        d = clean(json.load(open(f)))
        json.dump(d, open(f, "w"), indent=1)
