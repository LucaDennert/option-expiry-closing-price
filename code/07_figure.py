"""Step 7 - Figure 1 (effect of open interest on the final distance from the strike).

Input: results/table16_strike_distance.json, produced by 19_strike_distance.py
Output: paper/figures/strike_distance.pdf
"""
import json
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
# effect of ten times more open interest, in percentage points
d = json.load(open(os.path.join(HERE, "..", "results", "table16_strike_distance.json")))
keys = ["d_0_10", "d_10_25", "d_25_50", "d_50_100", "d_100_200", "d_200_inf"]
labels = ["0-0.10%", "0.10-0.25%", "0.25-0.50%", "0.50-1%", "1-2%", "over 2%"]
f = math.log(10) * 100
est = [d["dist_" + k]["params"]["loi"] * f for k in keys]
err = [1.96 * d["dist_" + k]["se"]["loi"] * f for k in keys]
avg = [d["dist_" + k]["mean_dep"] * 100 for k in keys]
fig, ax = plt.subplots(figsize=(7.2, 3.0))
ax.bar(range(6), est, color=["#2b6cb0"] * 2 + ["#bdbdb2"] * 4, width=0.6, zorder=2)
ax.errorbar(range(6), est, yerr=err, fmt="none", ecolor="#333333", elinewidth=1, capsize=3, zorder=3)
ax.axhline(0, color="#333333", lw=0.8, zorder=4)
ax.set_xticks(range(6))
ax.set_xticklabels([f"{l}\n(avg. {a:.0f}%)" for l, a in zip(labels, avg)], fontsize=8.5)
ax.set_xlabel("Distance of the close from the strike", fontsize=9.5)
ax.set_ylabel("Change in probability (pp)")
ax.grid(axis="y", color="#e5e5e5", zorder=0)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
plt.tight_layout()
out = os.path.join(HERE, "..", "paper", "figures", "strike_distance.pdf")
os.makedirs(os.path.dirname(out), exist_ok=True)
plt.savefig(out)
print("saved", out)
