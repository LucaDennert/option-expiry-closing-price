"""Step 18 - Each stock compared with itself (plan: results/revision_plan.md, third addendum).

1. main pinning specification without third Fridays, and for stocks seen there both with and without expirations
2. stocks without weekly options: third Fridays (their expirations) against their own other Fridays
3. stock x date fixed effects: strikes of the same stock on the same day, by open interest at each strike
The sample code of 08_robustness.py is executed here, so that the sample and the variables are identical.
Output: ~/essay_data/results/table15_same_stock.json
"""
import os

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "08_robustness.py")).read()
head = src[:src.index("# distance-bin x volatility dummies as regressors")]
exec(compile(head.replace('"table6_robustness.json"', '"table15_tmp.json"'), "08_head", "exec"))
out = {}


def save():
    json.dump(out, open(OUT + "table15_same_stock.json", "w"), indent=1, default=float)


# ------------------------------------------------------------------ 1-2. main specification on sub-samples
dv = pd.get_dummies(S.dv, prefix="dv", drop_first=True, dtype=float)
S = pd.concat([S, dv], axis=1)
DV = list(dv.columns)
S["third"] = (S.date.dt.dayofweek == 4) & S.date.dt.day.between(15, 21)
# weekly options: a weekly expiration in the previous 91 days or on the day (no future information)
W = F.loc[F.is_exp & (F.ei == "w"), ["permno", "date"]].rename(columns={"date": "last_w"}).sort_values("last_w")
S = pd.merge_asof(S.sort_values("date"), W, left_on="date", right_on="last_w", by="permno")
S["weekly_name"] = (S.date - S.last_w).dt.days <= 91
O = S[~S.third & (S.date.dt.dayofweek == 4)]
both = O.groupby("permno").is_exp.agg(["mean", "size"])
both = both[(both["mean"] > 0) & (both["mean"] < 1)].index
Z = ["expx", "oir", "exp_oir"]
for lab, d in [("all", S), ("no_third_fridays", O), ("no_third_fridays_switchers", O[O.permno.isin(both)]),
               ("third_fridays_vs_own_other_fridays", S[~S.weekly_name & (S.date.dt.dayofweek == 4)])]:
    for dep in ["pin25", "pin10"]:
        r = run(res, f"{lab}_{dep}", dep, Z + DV, d)
        z = [c for c in Z if c in r.params.index]
        g = float(r.params["oir"] + r.params["exp_oir"])
        V = r.cov
        gs = float(np.sqrt(V.loc["oir", "oir"] + V.loc["exp_oir", "exp_oir"] + 2 * V.loc["oir", "exp_oir"]))
        out[f"{lab}_{dep}"] = {"nobs": int(r.nobs), "n_treated": int(d.is_exp.sum()), "stocks": int(d.permno.nunique()),
                               "params": {c: float(r.params[c]) for c in z}, "se": {c: float(r.std_errors[c]) for c in z},
                               "t": {c: float(r.tstats[c]) for c in z}, "gradient_expiring": {"est": g, "se": gs, "t": g / gs}}
        save()

# ------------------------------------------------------------------ 3. strikes of the same stock on the same day
base = F[F.optionable & F.vol20.notna()][["permno", "date", "is_exp", "ei", "prc", "mid_q", "prev_close", "vol20"]].copy()
base["vt"] = base.groupby("date").vol20.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
base["third"] = (base.date.dt.dayofweek == 4) & base.date.dt.day.between(15, 21)
lk = link[["secid", "permno", "sdate", "edate"]]
E, N = [], []
for y in range(2016, 2026):
    e = pd.read_parquet(P + f"strikes_exp_{y}.parquet", columns=["secid", "exdate", "k", "oi_t", "reported"])
    e = e[e.reported].rename(columns={"exdate": "date", "oi_t": "oi"}).drop(columns="reported")
    lv = pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "secid", "is_exp"])
    E.append(e.merge(lv[lv.is_exp][["permno", "date", "secid"]], on=["secid", "date"]))  # secid chosen in step 3
    g = pd.read_parquet(R + f"om_friday_nextgrid_{y}.parquet")
    for c in ["secid", "k", "oi_c", "oi_p"]:
        g[c] = g[c].astype("float64")
    g["date"] = pd.to_datetime(g.date)
    g["oi_next"] = g.oi_c + g.oi_p
    g = g.merge(lk, on="secid")
    g = g[(g.date >= g.sdate) & (g.date <= g.edate)]
    tot = g.groupby(["permno", "date", "secid"]).oi_next.sum().reset_index()
    tot = tot.sort_values(["oi_next", "secid"], ascending=[False, True])
    g = g.merge(tot.drop_duplicates(["permno", "date"])[["permno", "date", "secid"]], on=["permno", "date", "secid"])
    N.append(g[["permno", "date", "k", "oi_next"]])
E = pd.concat(E)[["permno", "date", "k", "oi"]]
N = pd.concat(N)
for d in (E, N):
    d["k"] = d.k.round(3)
E = E.groupby(["permno", "date", "k"], as_index=False).oi.sum()
N = N.groupby(["permno", "date", "k"], as_index=False).oi_next.sum()


def grid(d):
    """strikes within 2% of the previous close, stock-days with at least two of them, outcomes and controls"""
    d = d.merge(base, on=["permno", "date"])
    d["dist"] = (d.prev_close - d.k) / d.k * 1e4
    d = d[d.dist.abs() <= 200].copy()
    d["n"] = d.groupby(["permno", "date"]).k.transform("size")
    d = d[d.n >= 2].copy()
    c = (d.prc - d.k).abs() / d.k * 1e4
    d["pin25"], d["pin10"] = (c <= 25).astype(float), (c <= 10).astype(float)
    c = (d.mid_q - d.k).abs() / d.k * 1e4
    d["mid25"], d["mid10"] = (c <= 25).astype(float), (c <= 10).astype(float)
    d["cell"] = (np.floor(d.dist / 10).clip(-20, 19) + 20).astype(int).astype(str) + "_" + d.vt.astype(int).astype(str)
    for m in (1, 5, 10):
        d[f"r{m}"] = (np.isclose(d.k % m, 0) | np.isclose(d.k % m, m)).astype(float)
    return d


def fit(name, d, dep, xs, ctrl_exp=False):
    """OLS with stock x date fixed effects, weights 1/number of strikes, clustered by stock and date"""
    d = d.sort_values(["permno", "date"]).reset_index(drop=True)
    gid = pd.factorize(d.permno.astype(str) + "_" + d.date.dt.strftime("%Y%m%d"))[0]
    n = np.bincount(gid)
    w = 1 / n[gid]
    sw = np.sqrt(w)
    x = d.is_exp.values.astype("float64") if ctrl_exp else None  # controls free to differ on expiration days
    cols = [d[c].values.astype("float64") for c in xs]
    for m in ("r1", "r5", "r10"):
        cols += [d[m].values] + ([d[m].values * x] if ctrl_exp else [])
    cell, names = pd.factorize(d.cell)
    keep_ = np.where(np.bincount(cell) > 50)[0]

    def dm(a):  # within stock-day, then weighted
        return (a - (np.bincount(gid, a) / n)[gid]) * sw

    k_ = len(cols) + len(keep_) * (2 if ctrl_exp else 1)
    X = np.empty((len(d), k_), dtype="float32", order="F")
    for c, a in enumerate(cols):
        X[:, c] = dm(a)
    c = len(cols)
    for v in keep_:
        a = (cell == v).astype("float64")
        X[:, c] = dm(a)
        c += 1
        if ctrl_exp:
            X[:, c] = dm(a * x)
            c += 1
    y = dm(d[dep].values.astype("float64"))
    XX, Xy = np.zeros((k_, k_)), np.zeros(k_)
    parts = np.array_split(np.arange(len(d)), max(1, len(d) // 200000))
    for r in parts:
        z = X[r[0]:r[-1] + 1].astype("float64")
        XX += z.T @ z
        Xy += z.T @ y[r[0]:r[-1] + 1]
    A = np.linalg.pinv(XX, rcond=1e-8, hermitian=True)
    b = A @ Xy
    e = np.concatenate([y[r[0]:r[-1] + 1] - X[r[0]:r[-1] + 1].astype("float64") @ b for r in parts])
    s_, t_ = pd.factorize(d.permno)[0], pd.factorize(d.date)[0]

    def meat(g):
        m = np.column_stack([np.bincount(g, X[:, c] * e) for c in range(k_)])
        G = len(m)
        return m.T @ m * G / (G - 1)

    V = A @ (meat(s_) + meat(t_) - meat(gid)) @ A
    q = len(xs)
    se = np.sqrt(np.diag(V)[:q])
    o = {"nobs": len(d), "stock_days": int(len(n)), "stocks": int(d.permno.nunique()), "dates": int(d.date.nunique()),
         "mean_dep": float(np.average(d[dep], weights=w)),
         "params": dict(zip(xs, b[:q])), "se": dict(zip(xs, se)), "t": dict(zip(xs, b[:q] / se))}
    if q == 2:
        df, sd = b[0] - b[1], np.sqrt(V[0, 0] + V[1, 1] - 2 * V[0, 1])
        o["first_minus_second"] = {"est": float(df), "se": float(sd), "t": float(df / sd)}
    out[name] = o
    save()
    print(name, {k: v for k, v in o.items() if k not in ("se",)}, flush=True)


X = grid(E[E.date.isin(base.date.unique())])
X = X[X.is_exp].copy()
X["loi"] = np.log1p(X.oi)
rk = X.groupby(["permno", "date"]).oi
X["top"] = (rk.rank(method="first", ascending=False) == 1).astype(float)  # strike with the largest open interest
out["grid_expiring"] = {"rows": len(X), "strikes_per_stock_day": float(X.groupby(["permno", "date"]).size().mean()),
                        "sd_within_loi": float((X.loi - X.groupby(["permno", "date"]).loi.transform("mean")).std()),
                        "pin25_top": float(X[X.top == 1].pin25.mean()), "pin25_other": float(X[X.top == 0].pin25.mean())}
print(out["grid_expiring"], flush=True)
for dep in ["pin25", "pin10"]:
    fit(f"a_expiring_{dep}", X, dep, ["loi"])
    fit(f"a_expiring_top_{dep}", X, dep, ["top"])
    fit(f"a_expiring_third_{dep}", X[X.third], dep, ["loi"])
    fit(f"a_expiring_other_{dep}", X[~X.third], dep, ["loi"])

# the closing midpoint in place of the closing price, and the difference between the two
for b in (25, 10):
    X[f"gain{b}"] = X[f"pin{b}"] - X[f"mid{b}"]
    fit(f"a_expiring_mid{b}", X, f"mid{b}", ["loi"])
    fit(f"a_expiring_gain{b}", X, f"gain{b}", ["loi"])
# strikes at least 0.60% apart from each other, so that the bands do not overlap
X = X.sort_values(["permno", "date", "k"])
gap = X.groupby(["permno", "date"]).k.diff() / X.k
X["mingap"] = gap.groupby([X.permno, X.date]).transform("min")
out["disjoint"] = {"share_stock_days": float(X.drop_duplicates(["permno", "date"]).mingap.ge(0.006).mean())}
for dep in ["pin25", "pin10"]:
    fit(f"a_expiring_disjoint_{dep}", X[X.mingap >= 0.006], dep, ["loi"])

# b. open interest expiring today and at the next expiration, same strike (Fridays)
B = X[X.date.dt.dayofweek == 4].merge(N, on=["permno", "date", "k"], how="left")
B["oi_next"] = B.oi_next.fillna(0)
B["lnext"] = np.log1p(B.oi_next)
B = B[B.groupby(["permno", "date"]).oi_next.transform("sum") > 0]
for dep in ["pin25", "pin10"]:
    fit(f"b_today_vs_next_{dep}", B, dep, ["loi", "lnext"])

# c. Fridays without expiring options: open interest of the next expiration
Y = grid(N[N.date.isin(base.date.unique())])
Y = Y[~Y.is_exp & (Y.date.dt.dayofweek == 4)].copy()
Y["loi"] = np.log1p(Y.oi_next)
for dep in ["pin25", "pin10"]:
    fit(f"c_not_expiring_{dep}", Y, dep, ["loi"])
Xp = X[(X.oi > 0) & (X.date.dt.dayofweek == 4)].copy()
Xp = Xp[Xp.groupby(["permno", "date"]).k.transform("size") >= 2]
A_ = pd.concat([Xp, Y], ignore_index=True)
A_["loi_exp"] = A_.loi * A_.is_exp
s2 = A_.groupby("permno").is_exp.mean()
s2 = s2[(s2 > 0) & (s2 < 1)].index
for lab, d in [("all", A_), ("both_states", A_[A_.permno.isin(s2)]), ("no_third", A_[~A_.third])]:
    for dep in ["pin25", "pin10"]:
        fit(f"c_difference_{lab}_{dep}", d, dep, ["loi_exp", "loi"], ctrl_exp=True)
print("DONE", flush=True)
