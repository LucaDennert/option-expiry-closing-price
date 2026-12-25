"""Step 30 - Checks after the review of 25 December 2026 (results/diagnostic_plan.md, G)."""
import gc
import os

here = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(here, "25_fresh_oi.py")).read()
exec(s[:s.index("for d_ in (0, -1, -2, -3, -4, 1, 2, 3, 4):")])
CAP = 21.56  # 99th percentile of open interest over volume on the expiration day, all expirations
half = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "hs_rel", "adv20"]) for y in range(2016, 2026)])
B = B.merge(half, on=["permno", "date"], how="left")
del half
Bi = pd.Series(B.prev_close.values, index=pd.MultiIndex.from_arrays([B.permno, SESS.reindex(B.date).values]))
Bf = pd.Series(B.fac.values, index=Bi.index)
gc.collect()


def day(d_):
    fresh = "f0" if d_ >= 0 else f"f{-d_}"
    c = C[["permno", "E", "k", "third", "weekly", "facE", "iE", fresh]]
    c = c[c[fresh].notna()].copy()
    c["i"] = c.iE + d_
    c = c[c.i < len(SESS_D)]
    c["date"] = SESS_D[c.i.values.astype(int)]
    c = c.drop(columns="i").merge(B.drop(columns=["i", "r1d", "r5d"] + [f"a{j}" for j in range(2, 7)]), on=["permno", "date"])
    c = c[np.isclose(c.fac, c.facE)]
    c = c[c.is_exp] if d_ == 0 else c[~c.is_exp]
    c["g"] = c.permno.astype(str) + "_" + c.E.dt.strftime("%Y%m%d")
    # close of E-5, in the units of the expiration day: predetermined for every day of the window
    ix = pd.MultiIndex.from_arrays([c.permno, c.iE - 4])
    c["p5"] = Bi.reindex(ix).values / Bf.reindex(ix).values * c.facE.values
    c = grid2(c[(c.prev_close / c.k - 1).abs() <= 0.021].copy())
    oi = c[fresh].astype("float64")
    c["x"], c["oi"] = np.log1p(oi), oi
    c["lev"] = (oi * 100 / c.shvol20.where(c.shvol20 > 0) * 100).clip(upper=CAP)
    c = c[c.lev.notna()].copy()
    c["dx"] = c.pinx - c.midx
    c["eqp"] = ((c.prc - c.k).abs() < 1e-4).astype(float)  # exactly at the strike
    c["eqm"] = ((c.mid_q - c.k).abs() < 1e-4).astype(float)
    c["deq"] = c.eqp - c.eqm
    for w_ in (2, 5):
        c[f"d{w_}c"] = ((c.prc - c.k).abs() <= w_ / 100 + 1e-4).astype(float) - ((c.mid_q - c.k).abs() <= w_ / 100 + 1e-4).astype(float)
    return c


def again(z):
    """keep stock-days with two strikes left"""
    z = z[z.groupby("g").k.transform("size") >= 2].copy()
    z["n"] = z.groupby("g").k.transform("size")
    return z


GS = {}
for d_ in range(-4, 5):
    GS[d_] = set(day(d_).g.unique())
ALL9 = set.intersection(*GS.values())
OUTD["balanced_groups"] = {"all": len(ALL9), "day0": len(GS[0])}
print(OUTD["balanced_groups"], flush=True)
K = {}
Y = ["pin25", "pinx", "dx"]


def go(name, d_, z, xs, deps=Y, scale=100):
    for dep, r in est_many(z, deps, xs).items():
        r["I"] = r["I"].astype("float32")
        K[name, dep, d_] = r
        note(f"{name}_{dep}_d{d_:+d}", r, scale=scale)


for d_ in (0, -1, -2, -3, -4, 1, 2, 3, 4):
    c = day(d_)
    # G1 one cap for all samples and days
    go("cap_all", d_, c, ["lev"], ["pin25", "pinx", "dx", "eqp", "eqm", "deq", "d2c", "d5c"])
    go("cap_third", d_, c[c.third], ["lev"])
    go("cap_other", d_, c[~c.third], ["lev"])
    # G2 the same stock-expirations on all nine days; strikes near the close of E-5
    go("balanced", d_, c[c.g.isin(ALL9)], ["lev"])
    go("predet", d_, again(c[(c.p5 / c.k - 1).abs() <= 0.02]), ["lev"])
    # G3 forms
    lo = np.log1p(c.oi)
    sh = np.log(c.groupby("g").oi.transform("sum").clip(lower=1) * 100)  # open interest near the price, shares
    av = np.log(c.shvol20)
    c["lx_oi"], c["lx_adv"] = lo * (sh - sh.mean()), lo * (av - av.mean())
    c["lvl"] = c.oi.clip(upper=c.oi.quantile(0.99)) / 1000
    c["hsr"] = np.log(c.hs_rel.clip(lower=1e-6))
    c["lx_hs"] = lo * (c.hsr - c.hsr.mean())
    go("lvl", d_, c, ["lvl"], ["pin25"])
    go("lvl_lev", d_, c, ["lvl", "lev"], ["pin25"])
    go("scale", d_, c, ["x", "lx_oi", "lx_adv"], ["pin25"], 100 * L10)
    zz = c[c.hsr.notna()]
    go("scale_hs", d_, zz, ["x", "lx_oi", "lx_adv", "lx_hs"], ["pin25"], 100 * L10)
    # G4 one cent: by quoted spread in cents
    sp = 2 * c.hs_rel * c.mid_q * 100
    go("tight", d_, again(c[sp <= 2.01]), ["lev"], ["dx", "deq", "pinx"])
    go("wide", d_, again(c[sp > 2.01]), ["lev"], ["dx", "deq", "pinx"])
    json.dump(OUTD, open(OUT + "diag_review.json", "w"), indent=1, default=float)
    del c, zz
    gc.collect()
Q = [-4, -3, -2, -1, 1, 2, 3, 4]
for nm, dep in sorted({k[:2] for k in K}):
    for x in K[nm, dep, 0]["b"].index:
        s_ = 100 * L10 if nm.startswith("scale") else 100
        m = [(K[nm, dep, j], x, s_ / 8) for j in Q]
        a, b_ = combo(m), combo([(K[nm, dep, 0], x, s_)] + [(r, y, -w) for r, y, w in m])
        d0 = combo([(K[nm, dep, 0], x, s_)])
        OUTD[f"C_{nm}_{dep}_{x}"] = {"day0": d0, "around": a, "net": b_}
        print("CONTRAST", nm, dep, x, *[f"{n_} {v['est']:.4f} ({v['t']:.2f})" for n_, v in (("day0", d0), ("around", a), ("net", b_))], flush=True)
h = [(K["scale", "pin25", 0], "lx_oi", 1), (K["scale", "pin25", 0], "lx_adv", 1)]
OUTD["scale_sum"] = combo([(r, x, 100 * L10) for r, x, _ in h])
print("sum of the two interactions, day 0", OUTD["scale_sum"], flush=True)
json.dump(OUTD, open(OUT + "diag_review.json", "w"), indent=1, default=float)
print("DONE", flush=True)
