"""Step 19 - What kind of clustering is it? (plan: results/revision_plan.md, fifth addendum).

The strike-level test of 18_same_stock.py (strikes of the same stock on the same day; its sample code and its estimator are
executed here, so that they are identical), with
1. the open-interest gradient by starting distance: strikes that already lie within 0.25% of the previous close (staying in
   the band) and strikes that do not (entering it)
2. the whole distribution of the final distance from the strike, in six intervals
3. the reduction in distance, in bp
4. finer controls for volatility: deciles of past volatility, and of implied volatility, in place of terciles
Output: ~/essay_data/results/table16_strike_distance.json
"""
import os

here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "08_robustness.py")).read()
head = src[:src.index("# distance-bin x volatility dummies as regressors")]
exec(compile(head.replace('"table6_robustness.json"', '"table16_tmp.json"'), "08_head", "exec"))
src = open(os.path.join(here, "18_same_stock.py")).read()
head = src[src.index("# ------------------------------------------------------------------ 3. strikes"):
           src.index('for dep in ["pin25", "pin10"]:\n    fit(f"a_expiring_{dep}"')]
out = {}


def save():
    json.dump(out, open(OUT + "table16_strike_distance.json", "w"), indent=1, default=float)


exec(compile(head, "18_strikes", "exec"))

EDGES = [0, 10, 25, 50, 100, 200, np.inf]


def distances(d):
    a0, a1 = d.dist.abs(), (d.prc - d.k).abs() / d.k * 1e4
    red = a0 - a1
    d["reduction"] = red.clip(red.quantile(0.01), red.quantile(0.99))
    for lo, hi in zip(EDGES[:-1], EDGES[1:]):
        d[f"d_{lo}_{hi}"] = ((a1 <= hi) & ((a1 > lo) if lo else True)).astype(float)
    return d


BANDS = [f"d_{lo}_{hi}" for lo, hi in zip(EDGES[:-1], EDGES[1:])]
X = distances(X)
a0 = X.dist.abs()
for lab, m in [("in", a0 <= 25), ("mid", (a0 > 25) & (a0 <= 100)), ("far", a0 > 100)]:
    X[f"loi_{lab}"] = X.loi * m
    out[f"start_{lab}"] = {"rows": int(m.sum()), "pin25": float(np.average(X.pin25[m], weights=1 / X.n[m]))}

# 1. staying in the band and entering it
X["loi_out"] = X.loi_mid + X.loi_far
fit("stay_enter_pin25", X, "pin25", ["loi_in", "loi_out"])
fit("by_start_pin25", X, "pin25", ["loi_in", "loi_mid", "loi_far"])
fit("by_start_reduction", X, "reduction", ["loi_in", "loi_mid", "loi_far"])

# 2-3. distribution of the final distance, and its reduction
for b in BANDS:
    fit(f"dist_{b}", X, b, ["loi"])
fit("reduction", X, "reduction", ["loi"])
fit("reduction_third", X[X.third], "reduction", ["loi"])
fit("reduction_other", X[~X.third], "reduction", ["loi"])
B = X[X.date.dt.dayofweek == 4].merge(N, on=["permno", "date", "k"], how="left")
B["oi_next"] = B.oi_next.fillna(0)
B["lnext"] = np.log1p(B.oi_next)
B = B[B.groupby(["permno", "date"]).oi_next.transform("sum") > 0]
fit("reduction_today_vs_next", B, "reduction", ["loi", "lnext"])

# 4. deciles of volatility
iv = F.loc[F.is_exp, ["permno", "date", "sig_atm"]]
bv = base.copy()
bv["vd"] = bv.groupby("date").vol20.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
X = X.merge(bv[["permno", "date", "vd"]], on=["permno", "date"]).merge(iv, on=["permno", "date"], how="left")
u = X.drop_duplicates(["permno", "date"])[["permno", "date", "sig_atm"]].dropna()
u["ivd"] = pd.qcut(u.sig_atm.rank(method="first"), 10, labels=False)  # over the whole sample: the level matters here
X = X.merge(u[["permno", "date", "ivd"]], on=["permno", "date"], how="left")
b0 = X.cell.str.split("_").str[0]
for lab, c in [("vol20", "vd"), ("iv", "ivd")]:
    Z = X[X[c].notna()].copy()
    Z["cell"] = b0[Z.index] + "_" + Z[c].astype(int).astype(str)
    for dep in ["pin25", "pin10"]:
        fit(f"deciles_{lab}_{dep}", Z, dep, ["loi"])
print("DONE", flush=True)
