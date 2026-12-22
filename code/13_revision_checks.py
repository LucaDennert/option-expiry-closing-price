"""Step 13 - Quantities and checks added in the revision (plan: results/revision_plan.md, items 6-10).

The sample code of 08_robustness.py is executed here, so that the sample and the variables are identical.
Output: ~/essay_data/results/table10_revision.json
"""
import os

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "08_robustness.py")).read()
head = src[:src.index("# distance-bin x volatility dummies as regressors")]
exec(compile(head.replace('"table6_robustness.json"', '"table10_tmp.json"'), "08_head", "exec"))
out = {"kstar_changed": int((F.is_exp & (F.k_maxoi != F.k_old)).sum()), "n_treated": int(F.is_exp.sum()),
       "gamma_missing": int((F.is_exp & F.gam_int.isna()).sum()), "pin_base_rates": res["pin_base_rates"]}


def keep(name, r, cols):
    out[name] = {"nobs": int(r.nobs), "params": {k: float(r.params[k]) for k in cols},
                 "se": {k: float(r.std_errors[k]) for k in cols}, "t": {k: float(r.tstats[k]) for k in cols}}
    json.dump(out, open(OUT + "table10_revision.json", "w"), indent=1, default=float)


# ------------------------------------------------------------------ 6-7. expiration effect at given gamma ranks
def effects(name, exog, df, extra_fe=None):
    d = df.dropna(subset=["abs_auc"] + exog)
    r = run(res, name, "abs_auc", exog, df, extra_fe=extra_fe)
    keep(name, r, ["expx", "exp_gir"])
    V = r.cov
    mean = float(d.loc[d.is_exp, "gir"].mean())
    for lab, q in [("rank10", .1), ("rank50", .5), ("rank90", .9), ("mean_rank", mean)]:
        est = r.params["expx"] + q * r.params["exp_gir"]
        se = float(np.sqrt(V.loc["expx", "expx"] + q ** 2 * V.loc["exp_gir", "exp_gir"] + 2 * q * V.loc["expx", "exp_gir"]))
        out[name][lab] = {"rank": q, "effect": float(est), "se": se, "t": float(est / se),
                          "ci95": [float(est - 1.96 * se), float(est + 1.96 * se)]}
    print(name, "mean", out[name]["mean_rank"], flush=True)


F["hs_l"] = F[["permno", "date"]].merge(D.assign(hs_l=D.groupby("permno").hs_bp.shift(1))[["permno", "date", "hs_l"]],
                                         on=["permno", "date"], how="left").hs_l.values
F["year"] = F.date.dt.year
F = F.merge(F[F.optionable].groupby(["permno", "year"]).is_exp.mean().rename("sh_exp").reset_index(),
            on=["permno", "year"], how="left")
X = ["expx", "exp_gir"] + CTRL
O = F[F.optionable]
effects("T3_all", X, F)
effects("T3_optionable", X, O)
effects("T3_optionable_size", X, O, "size_dec")
effects("T3_optionable_liquidity", X, O, "liq_dec")
effects("T3_no_weeklies", X, O[O.sh_exp < 0.5])
effects("T3_optionable_liquidity_predetermined", ["expx", "exp_gir", "lmcap_l", "ladv", "vol20", "hs_l"], O, "liq_dec")

# ------------------------------------------------------------------ 8. gamma and implied volatility (expiring stock-days)
E = F[F.is_exp & F.gir.notna() & F.sig_atm.notna() & F.adist_prev.notna()].copy()
E["gr"] = E.groupby("date").gi.rank(pct=True)
E["gr30"] = E.groupby("date").gam_int30.rank(pct=True)
E["iv"] = wins(E.sig_atm)
E["iv2"] = E.iv ** 2
E["ldist"] = np.log1p(E.adist_prev)
E["iv_dec"] = E.groupby("date").sig_atm.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
for lab, ex, fe in [("base", ["gr"], "liq_dec"), ("iv", ["gr", "iv", "iv2", "ldist"], "liq_dec"),
                    ("date_x_iv", ["gr", "ldist"], "iv_dec"), ("gamma30", ["gr30"], "liq_dec"),
                    ("gamma30_iv", ["gr30", "iv", "iv2", "ldist"], "liq_dec")]:
    r = run(res, "IV_" + lab, "abs_auc", ex + CTRL, E, extra_fe=fe)
    keep("IV_" + lab, r, ex)

# ------------------------------------------------------------------ 9. pinning at the midpoint and in the last step
dv = pd.get_dummies(S.dv, prefix="dv", drop_first=True, dtype=float)
S = pd.concat([S, dv], axis=1)
DV = list(dv.columns)
for b in [25, 10]:
    S[f"mid{b}"] = ((S.mid_q - S.kstar).abs() / S.kstar * 1e4 <= b).astype(float)
    S[f"gain{b}"] = S[f"pin{b}"] - S[f"mid{b}"]
Z = ["expx", "oir", "exp_oir"]
for dep in ["pin25", "mid25", "gain25", "pin10", "mid10", "gain10"]:
    keep("P_" + dep, run(res, "P_" + dep, dep, Z + DV, S), Z)

# ------------------------------------------------------------------ 10. common support of open-interest intensity
q = S.groupby(["date", "is_exp"]).oi_int.quantile([.05, .95]).unstack().unstack("is_exp")
lo = q[.05].max(axis=1, skipna=False).rename("lo")
hi = q[.95].min(axis=1, skipna=False).rename("hi")
C = S.merge(lo, left_on="date", right_index=True).merge(hi, left_on="date", right_index=True)
C = C[(C.oi_int >= C.lo) & (C.oi_int <= C.hi)].copy()
C["oir"] = C.groupby("date").oi_int.rank(pct=True)
C["exp_oir"] = C.expx * C.oir
out["overlap"] = {"n_treated": int(C.is_exp.sum()), "n_placebo": int((~C.is_exp).sum())}
for dep in ["pin25", "pin10"]:
    keep("P_overlap_" + dep, run(res, "P_overlap_" + dep, dep, Z + DV, C), Z)
print("DONE", flush=True)
