"""Step 10 - Demand-pressure test of the dealer-gamma interpretation, adjusted contracts, index events.

The sample code of 08_robustness.py is executed here, so that the sample and the variables are identical.
Output: ~/essay_data/results/table7_demand.json
"""
import os

src08 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "08_robustness.py")).read()
head08 = src08[:src08.index("# distance-bin x volatility dummies as regressors")]
exec(compile(head08.replace('"table6_robustness.json"', '"table7_demand.json"'), "08_head", "exec"))
res = {}
dv = pd.get_dummies(S.dv, prefix="dv", drop_first=True, dtype=float)
S = pd.concat([S, dv], axis=1)
DV = list(dv.columns)

# ------------------------------------------------------------------ demand-pressure variables at K*
lk = link[["secid", "permno", "sdate", "edate"]]
P = []
A = []
for y in range(2016, 2026):
    p = pd.read_parquet(R + f"om_kstar_path_{y}.parquet")
    for c in ["secid", "k", "oi", "iv"]:
        p[c] = p[c].astype("float64")
    p["date"] = pd.to_datetime(p.date)
    p["exdate"] = pd.to_datetime(p.exdate)
    P.append(p)
    p = pd.read_parquet(R + f"om_kstar_path_jan_{y}.parquet")  # December sessions of early January expirations
    for c in ["secid", "k", "oi", "iv"]:
        p[c] = p[c].astype("float64")
    p["date"] = pd.to_datetime(p.date)
    p["exdate"] = pd.to_datetime(p.exdate)
    P.append(p)
    a = pd.read_parquet(R + f"om_adjusted_{y}.parquet")
    for c in ["secid", "oi_all", "oi_adj"]:
        a[c] = a[c].astype("float64")
    a["exdate"] = pd.to_datetime(a.exdate)
    A.append(a)
P = pd.concat(P)
A = pd.concat(A)
# pos = trading sessions before expiration (0 = expiration day, 1 = E-1, ...), from the CRSP calendar
days = pd.concat([pd.read_parquet(R + f"crsp_dsf_{y}.parquet", columns=["date"]) for y in range(2015, 2026)]).date
days = pd.DatetimeIndex(pd.to_datetime(days.drop_duplicates())).sort_values()
SESS = pd.Series(range(len(days)), index=days)
P["pos"] = SESS.reindex(P.exdate).values - SESS.reindex(P.date).values
P = P[P.pos.isin([0, 1, 5, 6])].copy()
P["ss"] = P.ss.astype(str).ne("0").astype(int)
# one row per secid-exdate-session at K*: call+put OI, mean IV, adjusted flag
gq = P.groupby(["secid", "exdate", "date", "pos"])
Q = gq.agg(iv=("iv", "mean"), k=("k", "first"), ss=("ss", "max"))
Q["oi"] = gq.oi.sum(min_count=1)
Q = Q.reset_index()
# OI is reported with a one-day lag: the report on date d is the position at the close of d-1.
oi_end = Q[Q.pos == 0][["secid", "exdate", "oi", "k"]].rename(columns={"oi": "oi_end", "k": "k_path"})      # close of E-1
oi_beg = Q[Q.pos == 5][["secid", "exdate", "oi"]].rename(columns={"oi": "oi_beg"})      # close of E-6
iv_end = Q[Q.pos == 1][["secid", "exdate", "iv"]].rename(columns={"iv": "iv_end"})      # close of E-1
iv_beg = Q[Q.pos == 6][["secid", "exdate", "iv"]].rename(columns={"iv": "iv_beg"})      # close of E-6
adjk = Q.groupby(["secid", "exdate"]).ss.max().rename("ss_k").reset_index()
Dm = oi_end.merge(oi_beg, on=["secid", "exdate"], how="left").merge(iv_end, on=["secid", "exdate"], how="left")
Dm = Dm.merge(iv_beg, on=["secid", "exdate"], how="left").merge(adjk, on=["secid", "exdate"], how="left")
Dm = Dm.merge(A, on=["secid", "exdate"], how="left")
Dm["d_oi"] = (Dm.oi_end - Dm.oi_beg) / Dm.oi_end          # share of final OI added in the last week
Dm["d_iv"] = Dm.iv_end - Dm.iv_beg
Dm["d_iv_rel_all"] = Dm.d_iv - Dm.groupby("exdate").d_iv.transform("median")  # first version: median over all strikes
Dm["adj_share"] = Dm.oi_adj / Dm.oi_all
Dm["adj_k"] = Dm.ss_k > 0
Dm = Dm.merge(lk, on="secid")
Dm = Dm[(Dm.exdate >= Dm.sdate) & (Dm.exdate <= Dm.edate)].drop_duplicates(["permno", "exdate", "secid"])
Dm = Dm.rename(columns={"exdate": "date"})[["permno", "date", "secid", "d_oi", "d_iv", "d_iv_rel_all", "adj_share", "adj_k",
                                              "k_path"]]
S = S.merge(Dm, on=["permno", "date", "secid"], how="left", validate="one_to_one")  # secid chosen in step 3
S.loc[S.is_exp & (S.k_path != S.kstar), ["d_oi", "d_iv", "d_iv_rel_all"]] = np.nan  # same strike as the pinning test
S.loc[~S.is_exp, "d_iv"] = np.nan
# change in implied volatility net of the median of the same expiration date IN THE PINNING SAMPLE. In the last week the
# implied volatility of strikes far from the price rises relative to that of near-the-money strikes, so a median over all
# strikes (first version) classifies almost every near-the-money expiration as "IV down".
S["d_iv_rel"] = S.d_iv - S.groupby("date").d_iv.transform("median")
T = S[S.is_exp].copy()
res["demand_coverage"] = {"strike_mismatch": int((T.k_path != T.kstar).sum()), "n_treated": int(len(T)), "with_d_oi": int(T.d_oi.notna().sum()),
                          "with_d_iv": int(T.d_iv_rel.notna().sum()),
                          "share_oi_built": float((T.d_oi > 0).mean()),
                          "median_adj_share": float(T.adj_share.median()),
                          "share_kstar_adjusted": float(T.adj_k.mean())}
print(res["demand_coverage"], flush=True)

# Demand proxy (Garleanu, Pedersen and Poteshman 2009): open interest built in the last week while implied
# volatility at K* rose relative to the sample suggests end-user buying, i.e. dealers short gamma at K*.
T = T[T.d_oi.notna() & T.d_iv_rel.notna()].copy()
T["built"] = (T.d_oi > 0.10).astype(float)                   # at least 10% of final OI added in the last week
T["iv_up"] = (T.d_iv_rel > 0).astype(float)
T["buy"] = T.built * T.iv_up                                 # likely customer buying -> dealers short
T["sell"] = T.built * (1 - T.iv_up)                          # likely customer selling -> dealers long
T["oir_buy"] = T.oir * T.buy
T["oir_sell"] = T.oir * T.sell
T["oir_ivup"] = T.oir * T.iv_up
res["demand_groups"] = {"n": int(len(T)), "share_buy": float(T.buy.mean()), "share_sell": float(T.sell.mean()),
                        "pin25_buy": float(T[T.buy == 1].pin25.mean()),
                        "pin25_sell": float(T[T.sell == 1].pin25.mean()),
                        "pin25_notbuilt": float(T[T.built == 0].pin25.mean())}
print(res["demand_groups"], flush=True)
for dep in ["pin25", "pin10"]:
    r = run(res, f"D_{dep}_buy_sell", dep, ["oir", "buy", "sell", "oir_buy", "oir_sell"] + DV, T)
    for lab, w in {"gradient_buy": {"oir": 1, "oir_buy": 1}, "gradient_sell": {"oir": 1, "oir_sell": 1},
                   "buy_minus_sell": {"oir_buy": 1, "oir_sell": -1}}.items():
        v = pd.Series(w, dtype=float).reindex(r.params.index).fillna(0).values
        est, se = float(v @ r.params.values), float(np.sqrt(v @ r.cov.values @ v))
        res.setdefault("D_contrasts", {})[f"{dep}_{lab}"] = {"est": est, "se": se, "t": est / se}
    run(res, f"D_{dep}_ivup", dep, ["oir", "iv_up", "oir_ivup"] + DV, T)
# continuous version: OI-rank slope interacted with the relative IV change (in vol points, winsorised)
T["d_ivp"] = wins(T.d_iv_rel * 100)
T["oir_divp"] = T.oir * T["d_ivp"]
run(res, "D_pin25_continuous", "pin25", ["oir", "d_ivp", "oir_divp"] + DV, T)
# first version of the implied-volatility signal, reported for comparison
T["up1"] = (T.d_iv_rel_all > 0).astype(float)
T["buy1"], T["sell1"] = T.built * T.up1, T.built * (1 - T.up1)
T["oir_buy1"], T["oir_sell1"] = T.oir * T.buy1, T.oir * T.sell1
res["demand_groups"].update({"share_iv_up": float(T.iv_up.mean()), "share_iv_up_first_version": float(T.up1.mean())})
for dep in ["pin25", "pin10"]:
    run(res, f"D_{dep}_buy_sell_first_version", dep, ["oir", "buy1", "sell1", "oir_buy1", "oir_sell1"] + DV, T)

# ------------------------------------------------------------------ adjusted contracts and index events
spx = pd.read_parquet(R + "crsp_sp500list.parquet")
spx.columns = [c.lower() for c in spx.columns]
sc = [c for c in spx.columns if "start" in c][0]
ec = [c for c in spx.columns if "end" in c][0]
for c in (sc, ec):
    spx[c] = pd.to_datetime(spx[c])


def session(d, shift):  # the trading session `shift` positions from date d
    i = days.searchsorted(d) + shift
    return pd.Series(days[np.clip(i, 0, len(days) - 1)], index=d.index)


# an addition is effective on the first day of membership, so the index is rebalanced at the close of the previous
# session; a deletion at the close of the last day of membership
ev = pd.concat([pd.DataFrame({"permno": spx.permno, "date": session(spx[sc], -1)}),
                pd.DataFrame({"permno": spx.permno, "date": spx[ec]})]).drop_duplicates()
ev["permno"] = ev.permno.astype("int64")
S["permno"] = S.permno.astype("int64")
flag = set(zip(ev.permno, ev.date))
S["idx_event"] = [(p, d) in flag for p, d in zip(S.permno, S.date)]
# Russell reconstitution (FTSE Russell calendar): effective after the close of these Fridays
rus = pd.to_datetime(["2016-06-24", "2017-06-23", "2018-06-22", "2019-06-28", "2020-06-26", "2021-06-25", "2022-06-24",
                      "2023-06-23", "2024-06-28", "2025-06-27"])
S["russell"] = S.date.isin(rus)
S["adj_bad"] = S.is_exp & ((S.adj_share > 0.10) | (S.adj_k == True))
res["exclusion_counts"] = {"idx_event": int(S.idx_event.sum()), "russell_days": int(S[S.russell].date.nunique()),
                           "adj_bad": int(S.adj_bad.sum())}
print(res["exclusion_counts"], flush=True)
X = ["expx", "oir", "exp_oir"] + DV
run(res, "E_pin25_no_adjusted", "pin25", X, S[~S.adj_bad])
run(res, "E_pin25_no_index_events", "pin25", X, S[~S.idx_event & ~S.russell])
run(res, "E_pin25_all_exclusions", "pin25", X, S[~S.adj_bad & ~S.idx_event & ~S.russell])
# closing-move gradient among optionable stocks, same exclusions
F["permno"] = F.permno.astype("int64")
F["idx_event"] = [(p, d) in flag for p, d in zip(F.permno, F.date)]
F["russell"] = F.date.isin(rus)
XB = ["expx", "exp_gir"] + CTRL
keep = F.optionable & ~F.idx_event & ~F.russell
run(res, "E_abs_auc_optionable_no_index_events", "abs_auc", XB, F[keep])
json.dump({k: {kk: vv for kk, vv in v.items() if kk != "cov"} if isinstance(v, dict) else v for k, v in res.items()},
          open(OUT + "table7_demand.json", "w"), indent=1, default=float)
print("done", flush=True)
