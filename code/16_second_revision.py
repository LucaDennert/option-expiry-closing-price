"""Step 16 - Estimates added in the second revision (plan: results/revision_plan.md, second addendum).

A. Overnight reversals on optionable stocks (Table 6), with the closing move as measured and net of the half-spread.
B. Open-interest gradient of pinning on expiration days (placebo gradient plus difference), full sample and range of
   open-interest intensity common to expiring and placebo stock-days.
C. Sample counts quoted in the text.
The sample code of 08_robustness.py is executed here, so that the sample and the variables are identical.
Output: ~/essay_data/results/table13_second_revision.json
"""
import os

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "08_robustness.py")).read()
head = src[:src.index("# distance-bin x volatility dummies as regressors")]
exec(compile(head.replace('"table6_robustness.json"', '"table13_tmp.json"'), "08_head", "exec"))
out = {}


def keep(name, r, cols, sums=None):
    out[name] = {"nobs": int(r.nobs), "params": {k: float(r.params[k]) for k in cols},
                 "se": {k: float(r.std_errors[k]) for k in cols}, "t": {k: float(r.tstats[k]) for k in cols}}
    for lab, w in (sums or {}).items():
        v = pd.Series(w, dtype=float).reindex(r.params.index).fillna(0).values
        est, se = float(v @ r.params.values), float(np.sqrt(v @ r.cov.values @ v))
        out[name][lab] = {"est": est, "se": se, "t": est / se, "ci95": [est - 1.96 * se, est + 1.96 * se]}
    json.dump(out, open(OUT + "table13_second_revision.json", "w"), indent=1, default=float)
    print(name, json.dumps(out[name]), flush=True)


# ------------------------------------------------------------------ C. counts
A = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "prc", "r_cc_prev", "is_exp", "ei", "no_report"])
               for y in range(2016, 2026)])
A = A[A.date <= "2025-08-29"]
A = A[A.prc / np.exp(A.r_cc_prev) > 5]
d5 = D[(D.dow == 4) | D.exp_day]
e = d5[d5.is_exp]
ed = pd.DatetimeIndex(e.date.unique())
out["counts"] = {"stock_days_all": int(len(A)), "stocks_all": int(A.permno.nunique()),
                 "stock_days_analysis": int(len(D)), "stocks_analysis": int(D.permno.nunique()),
                 "expirations": int(len(e)), "expiration_dates": int(len(ed)),
                 "expiration_thursdays": int((ed.dayofweek == 3).sum()), "expiration_fridays": int((ed.dayofweek == 4).sum()),
                 "standard": int((e.ei == "std").sum()), "weekly": int((e.ei == "w").sum()),
                 "by_type": {str(k): int(v) for k, v in e.ei.value_counts(dropna=False).items()},
                 "gamma_intensity_median_pct": float(e.gam_int.median() * 100),
                 "gamma_intensity_p90_pct": float(e.gam_int.quantile(.9) * 100),
                 "cboe_window_expirations": int((S.is_exp & S.date.between("2022-07-01", "2022-12-30")).sum()),
                 "placebo_pin25_with_early_closes": None, "placebo_pin25": res["pin_base_rates"]["placebo_pin25"]}
print(json.dumps(out["counts"]), flush=True)

# ------------------------------------------------------------------ A. reversals
Rv = F[F.optionable & F.auc_bp.notna() & F.on_bp.notna()].copy()
raw = Rv.auc_proxy * 1e4
Rv["net"] = np.sign(raw) * (raw.abs() - Rv.hs_bp).clip(lower=0)
Rv["net"] = wins(Rv.net)
Rv["cc"] = wins(Rv.r_cc_prev * 1e4)
Rv["liq3"] = Rv.groupby("date").adv20.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
out["net_move"] = {"share_zero": float((Rv.net == 0).mean())}
TOT = {"non_expiring": {"x": 1}, "expiring_gr0": {"x": 1, "x_exp": 1}, "expiring_gr1": {"x": 1, "x_exp": 1, "x_exp_gir": 1},
       "expiring_mean": {"x": 1, "x_exp": 1, "x_exp_gir": float(Rv.loc[Rv.is_exp, "gir"].mean())}}
Rv = Rv[Rv.gir.notna()]


def rev(name, col, df):
    d = df.copy()
    d["x"] = d[col]
    d["x_exp"] = d.x * d.expx
    d["x_exp_gir"] = d.x * d.exp_gir
    keep(name, run(res, name, "on_bp", ["x", "x_exp", "x_exp_gir", "expx", "exp_gir"], d), ["x", "x_exp", "x_exp_gir"], TOT)


rev("rev_optionable", "auc_bp", Rv)
rev("rev_optionable_net", "net", Rv)
rev("rev_optionable_cc", "cc", Rv)
for g, lab in enumerate(["low", "mid", "high"]):
    rev(f"rev_optionable_liq_{lab}", "auc_bp", Rv[Rv.liq3 == g])
    rev(f"rev_optionable_net_liq_{lab}", "net", Rv[Rv.liq3 == g])

# ------------------------------------------------------------------ B. pinning gradients
dv = pd.get_dummies(S.dv, prefix="dv", drop_first=True, dtype=float)
S = pd.concat([S, dv], axis=1)
DV = list(dv.columns)
q = S.groupby(["date", "is_exp"]).oi_int.quantile([.05, .95]).unstack().unstack("is_exp")
lo = q[.05].max(axis=1, skipna=False).rename("lo")
hi = q[.95].min(axis=1, skipna=False).rename("hi")
C = S.merge(lo, left_on="date", right_index=True).merge(hi, left_on="date", right_index=True)
C = C[(C.oi_int >= C.lo) & (C.oi_int <= C.hi)].copy()
C["oir"] = C.groupby("date").oi_int.rank(pct=True)
C["exp_oir"] = C.expx * C.oir
Z = ["expx", "oir", "exp_oir"]
SUM = {"gradient_expiring": {"oir": 1, "exp_oir": 1}, "gap_at_top": {"expx": 1, "exp_oir": 1}}
for lab, df in [("full", S), ("common", C)]:
    for dep in ["pin25", "pin10"]:
        keep(f"pin_{lab}_{dep}", run(res, f"pin_{lab}_{dep}", dep, Z + DV, df), Z, SUM)
print("DONE", flush=True)
