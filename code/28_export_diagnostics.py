"""Step 28 - CSV files with the estimates of steps 21-23 and 26-27 (units: percentage points; signed order: basis points).

Regressors: loi, l6, x = log(1 + open interest), effect of ten times more; advw, adv = open interest over average daily volume,
effect of 1% of volume; H = order left by a long dealer, 1% of volume.
Output: ~/essay_data/results/table17_volume.csv, table19_diagnostics.csv
"""
import json
import os

OUT = os.path.expanduser("~/essay_data/results/")
d = json.load(open(OUT + "table17_volume.json"))
rows = ["row,regressor,obs,stock_days,stocks,mean_pct,b,se"]
for n, v in d.items():
    rows += [f"{n},{a},{v['nobs']},{v['groups']},{v['stocks']},{100 * v['mean']:.4g},{b['est']:.4g},{b['se']:.4g}"
             for a, b in v.items() if isinstance(b, dict)]
open(OUT + "table17_volume.csv", "w").write("\n".join(rows) + "\n")

rows = ["test,estimate,regressor,obs,b,se"]
for t in ("event_time", "main_forms", "signed_auction", "level_checks"):
    d = json.load(open(OUT + f"diag_{t}.json"))
    for n, v in d.items():
        if t == "event_time" and ("oi_E6" not in n or "_d" in n.replace("_day0", "")) or n.startswith("dist_"):
            continue  # days with open interest at E-1 are in table18; distributions of the order are not used
        if not isinstance(v, dict):
            rows.append(f"{t},{n},,,{v:.4g},")
        elif "est" in v:
            rows.append(f"{t},{n},,,{v['est']:.4g},{v['se']:.4g}")
        elif "nobs" in v:
            rows += [f"{t},{n},{a},{v['nobs']},{b['est']:.4g},{b['se']:.4g}" for a, b in v.items() if isinstance(b, dict)]
        else:
            rows += [f"{t},{n},{a},,{b:.4g}," for a, b in v.items() if not isinstance(b, dict)]
            rows += [f"{t},{n},{a}_{p},,{q:.4g}," for a, b in v.items() if isinstance(b, dict) for p, q in b.items()]
open(OUT + "table19_diagnostics.csv", "w").write("\n".join(rows) + "\n")
print(len(rows))
