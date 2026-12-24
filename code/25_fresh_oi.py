"""Step 25 - Event time with equally fresh open interest, path controls, next chain (diagnostic plan, E)."""
import gc
import os

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "diag_common.py")).read())
for v_ in ("F", "F0", "X0"):
    globals().pop(v_, None)
gc.collect()
C = chains()
C["oi1"] = C.oi_c + C.oi_p
C = C[["permno", "E", "k", "oi1"]]
b = []
lk = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "secid", "is_exp"]) for y in range(2016, 2026)])
lk = lk[lk.is_exp][["permno", "date", "secid"]].rename(columns={"date": "E"})
for y in range(2016, 2026):
    q = pd.read_parquet(R + f"om_oi_days_{y}.parquet").rename(columns={"exdate": "E"})
    q["E"] = pd.to_datetime(q.E)
    q["secid"], q["k"], q["oi"] = q.secid.astype("float64"), q.k.astype("float64").round(3), q.oi.astype("float64")
    q = q.merge(lk, on=["secid", "E"])
    q = q.groupby(["permno", "E", "k", "j"]).oi.sum().unstack("j")
    q.columns = [f"f{j}" for j in q.columns]
    b.append(q.reset_index())
b = pd.concat(b)
C = C.merge(b, on=["permno", "E", "k"], how="left")
C["f0"] = C.oi1
C["third"] = (C.E.dt.dayofweek == 4) & C.E.dt.day.between(15, 21)
C["iE"] = SESS.reindex(C.E).values
fac = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "fac"]) for y in range(2016, 2026)])
C = C.merge(fac.rename(columns={"date": "E", "fac": "facE"}), on=["permno", "E"])
B = D[D.optionable & D.vol20.notna() & ~D.date.isin(EARLY)][["permno", "date", "prc", "mid_q", "prc_prev", "vol20", "is_exp"]].copy()
B = B.rename(columns={"prc_prev": "prev_close"}).merge(fac, on=["permno", "date"], how="left")
B["vt"] = B.groupby("date").vol20.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
# past path: split-adjusted closes of the six sessions before d, in the units of day d
px = fac.merge(D[["permno", "date", "prc"]], on=["permno", "date"])
px["i"] = SESS.reindex(px.date).values
px["a"] = px.prc / px.fac  # comparable over time (03)
W = px.pivot(index="i", columns="permno", values="a")
L = {j: W.shift(j).stack().rename(f"a{j}") for j in range(1, 7)}
A = pd.concat(L.values(), axis=1).reset_index()
B["i"] = SESS.reindex(B.date).values
B = B.merge(A, on=["permno", "i"], how="left")
B["r1d"], B["r5d"] = B.a1 / B.a2 - 1, B.a1 / B.a6 - 1
for c in ("r1d", "r5d"):
    B[c] = B.groupby("date")[c].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)).fillna(2).astype(int)
for j in range(2, 7):
    B[f"a{j}"] = B[f"a{j}"] * B.fac
del px, W, L, A
gc.collect()
N = next_chain()
S = 100 * L10
KEEP = {}


def est_path(z, dep, xs):
    """est with the cells of E2(a) as further dummies"""
    b20 = np.floor(z.dist / 20).astype(int).astype(str)
    z = z.assign(c1=b20 + "_" + z.r1d.astype(str), c5=b20 + "_" + z.r5d.astype(str))
    return est(z, dep, xs, extra=["visits", "between", "r2p5", "r25_", "r50_", "r100_"], cats=("c1", "c5"))


for d_ in (0, -1, -2, -3, -4, 1, 2, 3, 4):
    c = C.copy()
    c["i"] = c.iE + d_
    c = c[c.i < len(SESS_D)]
    c["date"] = SESS_D[c.i.values.astype(int)]
    c = c.drop(columns="i").merge(B.drop(columns="i"), on=["permno", "date"])
    c = c[np.isclose(c.fac, c.facE)]
    c = c[c.is_exp] if d_ == 0 else c[~c.is_exp]
    c["g"] = c.permno.astype(str) + "_" + c.E.dt.strftime("%Y%m%d")
    fresh = "f0" if d_ >= 0 else f"f{-d_}"
    c = grid2(c[c[fresh].notna()].copy())  # strikes listed the evening before
    c["x"] = np.log1p(c[fresh])
    P5 = c[[f"a{j}" for j in range(2, 7)]].values
    c["visits"] = np.nansum(np.abs(P5 / c.k.values[:, None] - 1) <= 0.005, axis=1).astype(float)
    c["between"] = ((c.k >= np.nanmin(P5, axis=1)) & (c.k <= np.nanmax(P5, axis=1))).astype(float)
    for m, nm in ((2.5, "r2p5"), (25, "r25_"), (50, "r50_"), (100, "r100_")):
        c[nm] = (np.isclose(c.k % m, 0) | np.isclose(c.k % m, m)).astype(float)
    c = c.drop(columns=[f"a{j}" for j in range(1, 7)])
    for sub, m in [("all", None), ("third", c.third), ("other", ~c.third)]:
        z = c if m is None else c[m]
        for dep in ("pin25", "pin10"):
            if dep == "pin10" and sub != "all":
                continue
            KEEP["base", sub, dep, d_] = r = est(z, dep, ["x"])
            note(f"base_{sub}_{dep}_d{d_:+d}", r, scale=S)
        KEEP["path", sub, "pin25", d_] = r = est_path(z, "pin25", ["x"])
        note(f"path_{sub}_pin25_d{d_:+d}", r, scale=S)
        if d_ in (0, 1):
            f = z[z.E.dt.dayofweek == 4].merge(N.rename(columns={"date": "E"}), on=["permno", "E", "k"], how="left")
            f = f[f.groupby("g").oi_next.transform("count") > 0]
            f["xn"] = np.log1p(f.oi_next.fillna(0))
            note(f"next_{sub}_pin25_d{d_:+d}", est(f, "pin25", ["x", "xn"]), scale=S, contrasts=[("x", "xn")])
    json.dump(OUTD, open(OUT + "diag_fresh_oi.json", "w"), indent=1, default=float)
    del c, z
    gc.collect()
for kind in ("base", "path"):
    for sub in ("all", "third", "other"):
        z0 = KEEP[kind, sub, "pin25", 0]
        for lab, q in (("before", [-4, -3, -2, -1]), ("after", [1, 2, 3, 4]), ("d-1", [-1]), ("d+1", [1])):
            pr = [(KEEP[kind, sub, "pin25", j], "x", S / len(q)) for j in q]
            OUTD[f"{kind}_{sub}_mean_{lab}"] = combo(pr)
            OUTD[f"{kind}_{sub}_day0_minus_{lab}"] = combo([(z0, "x", S)] + [(a, x, -w) for a, x, w in pr])
            print(kind, sub, lab, OUTD[f"{kind}_{sub}_mean_{lab}"], OUTD[f"{kind}_{sub}_day0_minus_{lab}"], flush=True)
json.dump(OUTD, open(OUT + "diag_fresh_oi.json", "w"), indent=1, default=float)
print("DONE", flush=True)
