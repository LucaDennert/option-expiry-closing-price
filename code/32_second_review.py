"""Step 32 - Strikes fixed before the window, paired strikes, functional form, next expiration (diagnostic plan, H)."""
import gc
import os

here = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(here, "30_review_checks.py")).read()
exec(s[s.index("s = open("):s.index("def day(d_):")])
sec = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "secid", "is_exp"]) for y in range(2016, 2026)])
sec = sec[sec.is_exp][["permno", "date", "secid"]]
KEEPB = B.drop(columns=["i", "r1d", "r5d"] + [f"a{j}" for j in range(2, 7)])
SQ = 100 * (np.sqrt(6.310) - np.sqrt(0.2126))  # 10th to 90th percentile of the square root


def raw(d_):
    fresh = "f0" if d_ >= 0 else f"f{-d_}"
    c = C[["permno", "E", "k", "third", "facE", "iE", fresh]]
    c = c[c[fresh].notna()].copy()
    c["i"] = c.iE + d_
    c = c[c.i < len(SESS_D)]
    c["date"] = SESS_D[c.i.values.astype(int)]
    c = c.drop(columns="i").merge(KEEPB, on=["permno", "date"])
    c = c[np.isclose(c.fac, c.facE)]
    c = c[c.is_exp] if d_ == 0 else c[~c.is_exp]
    ix = pd.MultiIndex.from_arrays([c.permno, c.iE - 4])  # close of E-5 = previous close of session E-4
    c["p5"] = Bi.reindex(ix).values / Bf.reindex(ix).values * c.facE.values
    c["oi"] = c[fresh].astype("float64")
    c = c[((c.prev_close / c.k - 1).abs() <= 0.021) | ((c.p5 / c.k - 1).abs() <= 0.05)].copy()
    c["g"] = c.permno.astype(str) + "_" + c.E.dt.strftime("%Y%m%d")
    return prep(c)


def prep(c):
    c["lev"] = (c.oi * 100 / c.shvol20.where(c.shvol20 > 0) * 100).clip(upper=CAP)
    c["x"] = np.log1p(c.oi)
    return c[c.lev.notna()].copy()


def cells(c):
    """like grid2, without dropping the strikes that end up far from the price: 25-bp bins to 10%, one tail on each side"""
    c = c[c.groupby("g").k.transform("size") >= 2].copy()
    c["n"] = c.groupby("g").k.transform("size")
    c["dist"] = (c.prev_close - c.k) / c.k * 1e4
    for a, p in (("pin", "prc"), ("mid", "mid_q")):
        e = (c[p] - c.k).abs()
        c[a + "25"], c[a + "10"] = (e / c.k * 1e4 <= 25).astype(float), (e / c.k * 1e4 <= 10).astype(float)
        c[a + "x"] = (e <= 0.0101).astype(float)
    c["dx"] = c.pinx - c.midx
    v = c.dist.clip(-1000, 1000)
    b_ = np.where(v.abs() <= 200, np.floor(v / 10), np.sign(v) * (20 + np.floor((v.abs() - 200) / 25)))
    c["cell"] = pd.Series(b_, index=c.index).astype(int).astype(str) + "_" + c.vt.astype(int).astype(str)
    for m_ in (1, 5, 10):
        c[f"r{m_}"] = (np.isclose(c.k % m_, 0) | np.isclose(c.k % m_, m_)).astype(float)
    return c


K = {}


def go(name, d_, z, xs, deps, scale=100, contrasts=()):
    for dep, r in est_many(z, deps, xs).items():
        r["I"] = r["I"].astype("float32")
        K[name, dep, d_] = r
        note(f"{name}_{dep}_d{d_:+d}", r, scale=scale, contrasts=contrasts)


save = lambda: json.dump(OUTD, open(OUT + "diag_second_review.json", "w"), indent=1, default=float)  # noqa: E731
for d_ in (0, -1, -2, -3, -4, 1, 2, 3, 4):
    c = raw(d_)
    # H2 strikes fixed at the close of E-5
    f2 = cells(c[(c.p5 / c.k - 1).abs() <= 0.02])
    go("fix2", d_, f2, ["lev"], ["pin25", "pin10", "pinx", "dx"])
    go("fix2_third", d_, f2[f2.third], ["lev"], ["pin25", "pinx"])
    go("fix2_other", d_, f2[~f2.third], ["lev"], ["pin25", "pinx"])
    go("fix2_log", d_, f2, ["x"], ["pin25"], S)
    f5 = cells(c[(c.p5 / c.k - 1).abs() <= 0.05])
    go("fix5", d_, f5, ["lev"], ["pin25", "pinx", "dx"])
    del f2, f5
    dy = grid2(c[(c.prev_close / c.k - 1).abs() <= 0.021].copy())
    dy["dx"] = dy.pinx - dy.midx
    key = pd.MultiIndex.from_arrays([dy.g, dy.k])
    if d_ == 0:
        D0, K0 = dy, key
    else:  # paired strikes: in the sample on the expiration day and on day d
        a, b_ = cells(D0[K0.isin(key)]), cells(dy[key.isin(K0)])
        go("pair0", d_, a, ["lev"], ["pin25", "pinx"])
        go("pair", d_, b_, ["lev"], ["pin25", "pinx"])
        del a, b_
    # H4 functional form
    dy["sq"], dy["vsq"], dy["levv"] = np.sqrt(dy.lev), np.sqrt(dy.lev) * dy.vol20, dy.lev / dy.vol20.clip(lower=0.003)
    for v in ("vsq", "levv"):
        dy[v] = dy[v].clip(upper=dy[v].quantile(0.99)) / dy[v].std()
    for v in ("sq", "vsq", "levv"):
        go("form_" + v, d_, dy, [v], ["pin25"], SQ if v == "sq" else 100)
    go("form_lev_sq", d_, dy, ["lev", "sq"], ["pin25"])
    save()
    del c
    gc.collect()

# H3 next expiration at the same strikes, both quoted, zeros included
nx = []
for y in range(2016, 2026):
    q = pd.read_parquet(R + f"om_next_all_{y}.parquet")
    q["date"] = pd.to_datetime(q.date)
    q["secid"], q["k"], q["oi"] = q.secid.astype("float64"), q.k.astype("float64").round(3), q.oi.astype("float64")
    nx.append(q)
nx = pd.concat(nx)
f = D0[D0.E.dt.dayofweek == 4].drop(columns=["oi"]).assign(oi=D0.oi).merge(sec, on=["permno", "date"])
f["fri"] = 1
m = f.merge(nx.rename(columns={"oi": "oin"}), on=["secid", "date", "k"])
OUTD["next_overlap"] = {"strikes_expiring": len(f), "quoted_in_both": len(m), "zero_next": float((m.oin == 0).mean())}
print(OUTD["next_overlap"], flush=True)
m["levn"], m["xn"] = (m.oin * 100 / m.shvol20 * 100).clip(upper=CAP), np.log1p(m.oin)
m = cells(m)
for lab, z in (("all", m), ("third", m[m.third]), ("other", m[~m.third])):
    go(f"next_{lab}", 0, z, ["lev", "levn"], ["pin25", "pin10", "pinx", "dx"], 100, [("lev", "levn")])
    go(f"nextlog_{lab}", 0, z, ["x", "xn"], ["pin25", "pinx"], S, [("x", "xn")])
# Fridays on which nothing expires: open interest of the next expiration
lk2 = link[["secid", "permno", "sdate", "edate"]]
w_ = KEEPB[~KEEPB.is_exp & (KEEPB.date.dt.dayofweek == 4)]
q = nx[nx.date.isin(w_.date.unique())].merge(lk2, on="secid")
q = q[(q.date >= q.sdate) & (q.date <= q.edate)]
t = q.groupby(["permno", "date", "secid"]).oi.sum().reset_index().sort_values(["oi", "secid"], ascending=[False, True])
q = q.merge(t.drop_duplicates(["permno", "date"])[["permno", "date", "secid"]], on=["permno", "date", "secid"])
q = q.groupby(["permno", "date", "k"], as_index=False).oi.sum().merge(w_, on=["permno", "date"])
q["g"] = q.permno.astype(str) + "_" + q.date.dt.strftime("%Y%m%d")
q = grid2(prep(q[(q.prev_close / q.k - 1).abs() <= 0.021].copy()))
q["dx"] = q.pinx - q.midx
go("nothing_expiring", 0, q, ["lev"], ["pin25", "pinx", "dx"])
go("nothing_expiring_log", 0, q, ["x"], ["pin25"], S)
save()

Q = [-4, -3, -2, -1, 1, 2, 3, 4]
for nm, dep in sorted({k_[:2] for k_ in K}):
    if nm in ("pair", "pair0") or (nm, dep, 1) not in K:
        continue
    for x in K[nm, dep, 0]["b"].index:
        s_ = S if nm.endswith("log") else SQ if x == "sq" and nm == "form_sq" else 100
        ar = [(K[nm, dep, j], x, s_ / 8) for j in Q]
        o = {"day0": combo([(K[nm, dep, 0], x, s_)]), "around": combo(ar),
             "net": combo([(K[nm, dep, 0], x, s_)] + [(r, y_, -u) for r, y_, u in ar])}
        OUTD[f"C_{nm}_{dep}_{x}"] = o
        print("CONTRAST", nm, dep, x, *[f"{a} {v['est']:.4f} ({v['t']:.2f})" for a, v in o.items()], flush=True)
for dep in ("pin25", "pinx"):
    a = [(K["pair0", dep, j], "lev", 100 / 8) for j in Q]
    b_ = [(K["pair", dep, j], "lev", 100 / 8) for j in Q]
    o = {"day0": combo(a), "around": combo(b_), "net": combo(a + [(r, x, -u) for r, x, u in b_])}
    OUTD[f"C_pair_{dep}_lev"] = o
    print("CONTRAST pair", dep, *[f"{a_} {v['est']:.4f} ({v['t']:.2f})" for a_, v in o.items()], flush=True)
save()
print("DONE", flush=True)
