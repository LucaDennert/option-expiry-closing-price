"""Common code of the diagnostic scripts 21-23: sample of 08, strikes of 18, one estimator that keeps the influence of each cluster."""
import os

here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "08_robustness.py")).read()
exec(compile(src[:src.index("# distance-bin x volatility dummies as regressors")].replace(
    '"table6_robustness.json"', '"diag_tmp.json"'), "08_head", "exec"))
from scipy.special import ndtr  # noqa: E402

SESS_D = pd.concat([pd.read_parquet(R + f"crsp_dsf_{y}.parquet", columns=["date"]) for y in range(2015, 2026)]).date
SESS_D = pd.DatetimeIndex(pd.to_datetime(SESS_D.drop_duplicates())).sort_values()
SESS = pd.Series(range(len(SESS_D)), index=SESS_D)
L10 = np.log(10)


def chains():
    """strikes of every expiring chain with calls, puts, volume of the expiration day and open interest at E-6"""
    out = []
    for y in range(2016, 2026):
        e = pd.read_parquet(P + f"strikes_exp_{y}.parquet", columns=["secid", "exdate", "k", "oi_c", "oi_p", "reported"])
        e = e[e.reported].drop(columns="reported")
        v = pd.read_parquet(R + f"om_nearexp_strikes_{y}.parquet", columns=["secid", "date", "exdate", "k", "vol"])
        v = v[pd.to_datetime(v.date) == pd.to_datetime(v.exdate)]
        for c in ["secid", "k", "vol"]:
            v[c] = v[c].astype("float64")
        v["exdate"] = pd.to_datetime(v.exdate)
        e = e.merge(v.groupby(["secid", "exdate", "k"], as_index=False).vol.sum(), on=["secid", "exdate", "k"], how="left")
        b = pd.read_parquet(R + f"om_oi_before_{y}.parquet")
        for c in ["secid", "k", "oi_c6", "oi_p6"]:
            b[c] = b[c].astype("float64")
        b["exdate"] = pd.to_datetime(b.exdate)
        e = e.merge(b, on=["secid", "exdate", "k"], how="left")
        lv = pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "secid", "is_exp"])
        e = e.rename(columns={"exdate": "E"}).merge(lv[lv.is_exp][["permno", "date", "secid"]].rename(columns={"date": "E"}),
                                                    on=["secid", "E"])
        out.append(e)
    c = pd.concat(out)
    c["k"] = c.k.round(3)
    c = c.groupby(["permno", "E", "k"], as_index=False)[["oi_c", "oi_p", "vol", "oi_c6", "oi_p6"]].sum(min_count=1)
    return c


def next_chain():
    """open interest of the next expiration by strike, Fridays (secid as in 18)"""
    lk, out = link[["secid", "permno", "sdate", "edate"]], []
    for y in range(2016, 2026):
        g = pd.read_parquet(R + f"om_friday_nextgrid_{y}.parquet")
        for c in ["secid", "k", "oi_c", "oi_p"]:
            g[c] = g[c].astype("float64")
        g["date"] = pd.to_datetime(g.date)
        g["oi_next"] = g.oi_c + g.oi_p
        g = g.merge(lk, on="secid")
        g = g[(g.date >= g.sdate) & (g.date <= g.edate)]
        t = g.groupby(["permno", "date", "secid"]).oi_next.sum().reset_index()
        t = t.sort_values(["oi_next", "secid"], ascending=[False, True]).drop_duplicates(["permno", "date"])
        g = g.merge(t[["permno", "date", "secid"]], on=["permno", "date", "secid"])
        out.append(g[["permno", "date", "k", "oi_next"]])
    n = pd.concat(out)
    n["k"] = n.k.round(3)
    return n.groupby(["permno", "date", "k"], as_index=False).oi_next.sum()


def grid2(d, lim=200):
    """d has permno, date, k, prc, mid_q, prev_close, vt; strikes within lim bp of the previous close, at least two"""
    d["dist"] = (d.prev_close - d.k) / d.k * 1e4
    d = d[d.dist.abs() <= lim].copy()
    d["n"] = d.groupby("g").k.transform("size")
    d = d[d.n >= 2].copy()
    for a, p in (("pin", "prc"), ("mid", "mid_q")):
        c = (d[p] - d.k).abs()
        d[a + "25"], d[a + "10"] = (c / d.k * 1e4 <= 25).astype(float), (c / d.k * 1e4 <= 10).astype(float)
        d[a + "x"] = (c <= 0.0101).astype(float)  # within one cent of the strike
    b = np.where(d.dist.abs() <= 200, np.floor(d.dist / 10), np.sign(d.dist) * (20 + np.floor((d.dist.abs() - 200) / 25)))
    d["cell"] = pd.Series(b, index=d.index).astype(int).astype(str) + "_" + d.vt.astype(int).astype(str)
    for m in (1, 5, 10):
        d[f"r{m}"] = (np.isclose(d.k % m, 0) | np.isclose(d.k % m, m)).astype(float)
    return d


def est_many(d, deps, xs, extra=(), cats=()):
    """OLS with group (g) effects, weights 1/n, distance x volatility and round-number controls (cats: further sets of dummies); influence by
    cluster kept; one result per outcome in deps"""
    d = d.sort_values("g")
    gid = pd.factorize(d.g)[0]
    n = np.bincount(gid)
    w = 1 / n[gid]
    sw = np.sqrt(w)
    dums = []
    for c in ("cell", *cats):
        f = pd.factorize(d[c])[0]
        dums += [(f, v) for v in np.where(np.bincount(f) > 50)[0]]
    cols = [d[c].values.astype("float64") for c in list(xs) + ["r1", "r5", "r10"] + list(extra)]

    def dm(a):
        return (a - (np.bincount(gid, a) / n)[gid]) * sw

    q, k = len(xs), len(cols) + len(dums)
    X = np.empty((len(d), k), dtype="float32", order="F")
    for j, a in enumerate(cols):
        X[:, j] = dm(a)
    for j, (f, v) in enumerate(dums):
        X[:, len(cols) + j] = dm((f == v).astype("float64"))
    XX = np.zeros((k, k))
    B = np.array_split(np.arange(len(d)), max(1, len(d) // 200000))
    for r in B:
        z = X[r[0]:r[-1] + 1].astype("float64")
        XX += z.T @ z
    A = np.linalg.pinv(XX, rcond=1e-8, hermitian=True)
    out = {}
    for dep in deps:
        y, Xy = dm(d[dep].values.astype("float64")), np.zeros(k)
        for r in B:
            Xy += X[r[0]:r[-1] + 1].astype("float64").T @ y[r[0]:r[-1] + 1]
        b = A @ Xy
        inf = np.concatenate([(X[r[0]:r[-1] + 1].astype("float64") @ A[:, :q]) *
                              (y[r[0]:r[-1] + 1] - X[r[0]:r[-1] + 1].astype("float64") @ b)[:, None] for r in B])
        I = pd.DataFrame(inf, columns=list(xs))
        I["s"], I["t"] = d.permno.values, d.date.values
        I = I.groupby(["s", "t"]).sum()
        out[dep] = {"b": pd.Series(b[:q], index=list(xs)), "I": I, "nobs": len(d), "groups": int(len(n)),
                    "stocks": int(d.permno.nunique()), "mean": float(np.average(d[dep], weights=w))}
    return out


def est(d, dep, xs, extra=(), cats=()):
    return est_many(d, [dep], xs, extra, cats)[dep]


def combo(parts):
    """linear combination of coefficients of different regressions: [(result, regressor, weight), ...]"""
    b = sum(w * r["b"][x] for r, x, w in parts)
    I = pd.concat([r["I"][x] * w for r, x, w in parts]).groupby(level=[0, 1]).sum()

    def v(g):
        return float((g ** 2).sum() * len(g) / (len(g) - 1))
    V = v(I.groupby(level=0).sum()) + v(I.groupby(level=1).sum()) - v(I)
    return {"est": float(b), "se": float(np.sqrt(V)), "t": float(b / np.sqrt(V))}


def ols(d, dep, xs, fe="date"):
    """OLS with one absorbed effect, clustered by stock and date"""
    d = d.dropna(subset=[dep] + list(xs))
    g = pd.factorize(d[fe])[0]
    n = np.bincount(g)
    M = np.column_stack([d[c].values.astype("float64") for c in [dep] + list(xs)])
    M = M - np.column_stack([(np.bincount(g, M[:, j]) / n)[g] for j in range(M.shape[1])])
    y, X = M[:, 0], M[:, 1:]
    A = np.linalg.inv(X.T @ X)
    b = A @ X.T @ y
    I = pd.DataFrame((X @ A) * (y - X @ b)[:, None], columns=list(xs))
    I["s"], I["t"] = d.permno.values, d.date.values
    return {"b": pd.Series(b, index=list(xs)), "I": I.groupby(["s", "t"]).sum(), "nobs": len(d),
            "stocks": int(d.permno.nunique()), "mean": float(d[dep].mean()), "groups": int(len(n))}


OUTD = {}


def note(name, r, xs=None, scale=1.0, contrasts=()):
    o = {k: r[k] for k in ("nobs", "groups", "stocks", "mean")}
    for x in (xs or r["b"].index):
        c = combo([(r, x, scale)])
        o[x] = c
    for a, b in contrasts:
        o[f"{a} minus {b}"] = combo([(r, a, scale), (r, b, -scale)])
    OUTD[name] = o
    print(name, r["nobs"], round(r["mean"], 4), {k: (round(v["est"], 3), round(v["t"], 2)) for k, v in o.items() if isinstance(v, dict)},
          flush=True)
