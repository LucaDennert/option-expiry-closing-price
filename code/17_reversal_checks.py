"""Step 17 - Is the extra overnight reversal on expiration days a matter of liquidity or of third Fridays?

Optionable stocks, Fridays and expiration Thursdays. overnight = b x + c x Exp + controls, stock and date fixed effects,
where x is the closing move (as measured, or net of the closing half-spread). c is the average difference in slope.
  (1) no further slopes   (2) a slope of x for each within-date liquidity decile   (3) as (2), plus x x third Friday
  (4) as (2), by liquidity half   (5) as (1), stocks without weekly options
  (6) as (3), third Fridays of March, June, September and December (index futures expiration and index rebalancing)
      separated from the other third Fridays
and, for stock-days near K*, the change in the distance to K* from the close to the next open.
Output: ~/essay_data/results/table14_reversal_checks.json
"""
import os

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "08_robustness.py")).read()
head = src[:src.index("res = {}\n# ------------------------------------------------------------------ A. pinning")]
exec(compile(head.replace('"table6_robustness.json"', '"table14_tmp.json"'), "08_head", "exec"))
res, out = {}, {}
raw = D.auc_proxy * 1e4
D["net"] = wins(np.sign(raw) * (raw.abs() - D.hs_bp).clip(lower=0))  # winsorised on the whole panel, like the raw move
F = F.merge(D[["permno", "date", "net"]], on=["permno", "date"], how="left")
R_ = F[F.optionable & F.auc_bp.notna() & F.on_bp.notna()].copy()
R_["third"] = ((R_.date.dt.dayofweek == 4) & R_.date.dt.day.between(15, 21)).astype(float)
R_["ldec"] = R_.groupby("date").adv20.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
R_["year"] = R_.date.dt.year
R_["sh_exp"] = R_.groupby(["permno", "year"]).is_exp.transform("mean")
out["sample"] = {"n": int(len(R_)), "share_net_zero": float((R_.net == 0).mean()),
                 "median_adv_expiring_m": float(R_[R_.is_exp].adv20.median() / 1e6),
                 "median_adv_not_expiring_m": float(R_[~R_.is_exp].adv20.median() / 1e6)}
for v, col in [("raw", "auc_bp"), ("net", "net")]:
    d = R_.copy()
    d["x"] = d[col]
    d["x_exp"] = d.x * d.expx
    d["x_third"] = d.x * d.third
    d["x_third_q"] = d.x_third * d.date.dt.month.isin([3, 6, 9, 12])
    d["x_third_nq"] = d.x_third - d.x_third_q
    LD = []
    for j in range(10):
        d[f"x_l{j}"] = d.x * (d.ldec == j)
        d[f"l{j}"] = (d.ldec == j).astype(float)
        LD.append(f"x_l{j}")
    LV = [f"l{j}" for j in range(1, 10)]
    specs = {"1_base": (["x", "x_exp", "expx"], d), "2_liq_slopes": (LD + ["x_exp", "expx"] + LV, d),
             "3_liq_third": (LD + ["x_exp", "x_third", "expx"] + LV, d),
             "4_less_liquid_half": (LD + ["x_exp", "expx"] + LV, d[d.ldec < 5]),
             "4_more_liquid_half": (LD + ["x_exp", "expx"] + LV, d[d.ldec >= 5]),
             "5_no_weeklies": (["x", "x_exp", "expx"], d[d.sh_exp < 0.5]),
             "6_liq_third_quarterly": (LD + ["x_exp", "x_third_q", "x_third_nq", "expx"] + LV, d)}
    for s, (ex, df) in specs.items():
        r = run(res, f"{v}_{s}", "on_bp", ex, df)
        k = [c for c in ["x", "x_exp", "x_third", "x_third_q", "x_third_nq"] + LD if c in r.params.index]
        out[f"{v}_{s}"] = {"nobs": int(r.nobs), "params": {c: float(r.params[c]) for c in k},
                           "se": {c: float(r.std_errors[c]) for c in k}, "t": {c: float(r.tstats[c]) for c in k}}
        for lab, w in {"quarterly_minus_other": {"x_third_q": 1, "x_third_nq": -1},
                       "quarterly_total": {"x_exp": 1, "x_third_q": 1}, "other_total": {"x_exp": 1, "x_third_nq": 1}}.items():
            if "x_third_q" in r.params.index:
                v_ = pd.Series(w, dtype=float).reindex(r.params.index).fillna(0).values
                est, se = float(v_ @ r.params.values), float(np.sqrt(v_ @ r.cov.values @ v_))
                out[f"{v}_{s}"][lab] = {"est": est, "se": se, "t": est / se}
        json.dump(out, open(OUT + "table14_reversal_checks.json", "w"), indent=1, default=float)
        print(v, s, r.nobs, {c: (round(r.params[c], 3), round(r.tstats[c], 2)) for c in k}, flush=True)
# after the close: does the price move away from K* again? Change in the distance to K*, in bp of K* (positive = away)
Q = F[F.kstar.notna() & (F.adist_prev <= 200) & F.r_on.notna()].copy()
Q["away"] = wins((Q.prc * np.exp(Q.r_on) - Q.kstar).abs() / Q.kstar * 1e4 - Q.adist_close)
Q["toward"] = wins(Q.toward_bp)
Q["tw_exp"] = Q.toward * Q.expx
r = run(res, "away_from_strike", "away", ["toward", "tw_exp", "expx"], Q)
out["away_from_strike"] = {"nobs": int(r.nobs), "params": r.params.to_dict(), "se": r.std_errors.to_dict(), "t": r.tstats.to_dict()}
json.dump(out, open(OUT + "table14_reversal_checks.json", "w"), indent=1, default=float)
print("away", r.params.to_dict(), r.tstats.to_dict())
print("DONE", flush=True)
