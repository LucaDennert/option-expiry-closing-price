"""Step 29 - How large should the effect be? Simulation of equations (4) and of the short-dealer case (no data needed).

Undistorted price: normal, daily volatility lognormal around 1.77%. Strikes: spacing around 1.2%, within 2% of the previous close, at
least two. Open interest over average daily volume at each strike: lognormal with the median (1.39%) and the dispersion of the data
(results/table19_diagnostics.csv, "intensity"). Price impact of an order of Q (share of daily volume): c x volatility x sqrt(Q).
Net dealer position: theta x open interest, short with probability `short`. The strike nearest to the undistorted price clears.
The regression is the one of the main test: within stock-day, weight 1/n, net of the probability implied by distance and volatility.
Output: results/table20_model_size.csv (pp for 1% of daily volume, and for ten times more open interest)
"""
import os

import numpy as np
from scipy.special import ndtr

N = 1_500_000
rng = np.random.default_rng(21048)
z = rng.standard_normal
sig, gap = 0.0177 * np.exp(0.35 * z(N)), np.maximum(np.exp(np.log(0.012) + 0.45 * z(N)), 0.004)
off = rng.random(N) * gap
k = off[:, None] + np.arange(-6, 6) * gap[:, None]
q = np.exp(np.log(0.0139) + 0.95 * z(N)[:, None] + 0.9 * z((N, 12)))
ok = (np.abs(k) <= 0.02)
keep = ok.sum(1) >= 2
sig, k, q, ok = sig[keep], k[keep], q[keep], ok[keep]
n = ok.sum(1)
p = sig * z(len(sig))
flip = rng.random(q.shape)
near = np.argmin(np.where(ok, np.abs(p[:, None] - k), np.inf), axis=1)
i = np.arange(len(p))
K, Q, U = k[i, near], q[i, near], flip[i, near]
D0 = ndtr(-K / sig)
base = ndtr((k + 0.0025) / sig[:, None]) - ndtr((k - 0.0025) / sig[:, None])


def slope(x, y):
    def dm(a):
        a = np.where(ok, a, 0)
        return np.where(ok, a - (a.sum(1) / n)[:, None], 0)
    x, y = dm(x), dm(y)
    return 100 * ((x * y).sum(1) / n).sum() / ((x * x).sum(1) / n).sum()


rows = ["impact_c,net_share,short_share,pp_per_1pct_of_volume,pp_per_tenfold_oi,pp_per_1pct_of_volume_exactly_at_strike"]
for c in (0.5, 1.0, 2.0):
    for th in (0.1, 0.2, 0.4):
        for sh in (0.0, 0.3):
            B = c * sig * np.sqrt(th * Q)
            lo, hi, up = K - B * D0, K + B * (1 - D0), p > K
            long_ = np.where((p >= lo) & (p <= hi), K, np.where(up, p - B * (1 - D0), p + B * D0))
            short = np.where(up, p + B * (1 - D0), p - B * D0)
            f = np.where(U < sh, short, long_)
            y = (np.abs(f[:, None] - k) <= 0.0025) - base
            x1 = np.minimum(100 * q, 21.56)
            rows.append(f"{c},{th},{sh},{slope(x1, y):.3f},{slope(np.log10(q), y):.2f},"
                        f"{slope(x1, np.abs(f[:, None] - k) < 1e-9):.3f}")
            print(rows[-1], flush=True)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "table20_model_size.csv")
open(out, "w").write("\n".join(rows) + "\n")
