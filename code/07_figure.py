"""Step 7 - Figure 1 (the days around the expiration).

Input: results/table18_event_time.csv, produced by 25_fresh_oi.py and 27_volume_table.py
Output: paper/figures/event_time.pdf
"""
import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCALE = 6.310 - 0.2126  # from the 10th to the 90th percentile of open interest over daily volume (table19, "intensity")
d = {(r["measure"], r["sample"], r["outcome"]): r for r in csv.DictReader(open(os.path.join(HERE, "..", "results", "table18_event_time.csv")))}
days = list(range(-4, 5))
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9))
for ax, o, title in [(axes[0], "pin25", "(a) Close within 0.25% of the strike"),
                     (axes[1], "dx", "(b) Within one cent: closing price minus midpoint")]:
    r = d["lev", "all", o]
    y = [float(r[f"b{j:+d}"]) * SCALE for j in days]
    e = [1.96 * float(r[f"se{j:+d}"]) * SCALE for j in days]
    c = ["#2b6cb0" if j == 0 else "#8a8a80" for j in days]
    ax.axhline(0, color="#333333", lw=0.8, zorder=1)
    for j, a, b, k in zip(days, y, e, c):
        ax.errorbar(j, a, yerr=b, fmt="o", color=k, ecolor=k, ms=4.5, elinewidth=1.2, capsize=3, zorder=3)
    ax.set_title(title, fontsize=9)
    ax.set_xticks(days)
    ax.set_xticklabels([f"{j:+d}" if j else "0" for j in days], fontsize=8.5)
    ax.tick_params(axis="y", labelsize=8.5)
    ax.set_xlabel("Trading days from the expiration", fontsize=9)
    ax.grid(axis="y", color="#e5e5e5", zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
axes[0].set_ylabel("Effect (percentage points)", fontsize=9)
plt.tight_layout()
out = os.path.join(HERE, "..", "paper", "figures", "event_time.pdf")
plt.savefig(out)
print("saved", out)
