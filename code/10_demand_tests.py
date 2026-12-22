"""Step 10 - Demand-pressure test of the dealer-gamma interpretation, adjusted contracts, index events.

Sample construction identical to 08_robustness.py (copied below).

Step 8 - Revisions after referee-style feedback.

A. Pinning, redone so that it does not rest on gamma (which is mechanically high when the price starts near a strike):
   * intensity measured with open interest only: OI at K* (x100 shares) / 20-day average share volume
   * the same measure for treated (expiring OI) and placebo (next expiration's OI) stock-days, so that the slope
     can be estimated in both groups and compared (Exp x OI-rank is the DIFFERENCE in slopes)
   * fixed effects for 10-bp bins of the starting distance |prev close - K*| interacted with volatility terciles
   * date fixed effects (or date x size-decile), stock fixed effects, early-close days excluded
B. Size / liquidity: |closing move| with date x size-decile and date x liquidity-decile fixed effects, optionable
   stocks only, and names without weekly expirations.
C. Corrected magnitudes: model-based percentage effect on |closing move|; total reversal slopes with 95% CIs.
Output: ~/essay_data/results/table6_robustness.json
"""
import json
import os
import warnings

import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS

warnings.filterwarnings("ignore")
P = os.path.expanduser("~/essay_data/proc/")
R = os.path.expanduser("~/essay_data/raw/")
OUT = os.path.expanduser("~/essay_data/results/")
CTRL = ["lmcap", "ladv", "hs_bp", "vol20"]
CTRL_PRE = ["lmcap_l", "ladv", "vol20"]  # predetermined controls only (no same-day spread)
COLS = ["permno", "date", "prc", "mid_q", "hs_rel", "auc_proxy", "r_on", "r_cc_prev", "adv20", "vol20", "dlycap",
        "dlyvol", "optionable", "is_exp", "gam_int", "k_maxoi", "oi_maxk", "ei",
        "no_report", "gam_int30", "sig_atm", "k_old"]
# NYSE early closes (13:00) in the sample period
EARLY = pd.to_datetime(["2016-11-25", "2017-07-03", "2017-11-24", "2018-07-03", "2018-11-23", "2018-12-24",
                        "2019-07-03", "2019-11-29", "2019-12-24", "2020-11-27", "2020-12-24", "2021-11-26",
                        "2022-11-25", "2023-07-03", "2023-11-24", "2024-07-03", "2024-11-29", "2024-12-24",
                        "2025-07-03"])


def wins(s, p=0.01):
    lo, hi = s.quantile([p, 1 - p])
    return s.clip(lo, hi)


def run(res, name, dep, exog, df, fe="date", extra_fe=None):
    """Stock FE + date FE, or stock FE + one combined categorical FE; two-way clustered SEs (stock, day)."""
    need = [dep] + exog + ([fe] if fe != "date" else [])
    d = df.replace([np.inf, -np.inf], np.nan).dropna(subset=need).copy()
    exog = [c for c in exog if d[c].abs().sum() > 0]  # drop dummies that are empty in a sub-sample
    if extra_fe is not None:  # absorb an additional categorical by combining it with the time dimension
        d["_fe"] = pd.factorize(d["date"].astype(str) + "_" + d[extra_fe].astype(str))[0]
        fe = "_fe"
    d = d.set_index(["permno", "date"])
    clusters = pd.DataFrame({"stock": d.index.get_level_values(0).astype("int64"),
                             "day": pd.factorize(d.index.get_level_values(1))[0]}, index=d.index)
    if fe == "date":
        mod = PanelOLS(d[dep], d[exog], entity_effects=True, time_effects=True)
    else:
        mod = PanelOLS(d[dep], d[exog], entity_effects=True, other_effects=d[[fe]])
    r = mod.fit(cov_type="clustered", clusters=clusters)
    res[name] = {"nobs": int(r.nobs), "params": r.params.to_dict(), "t": r.tstats.to_dict(),
                 "cov": r.cov.to_dict()}
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "cov"} if isinstance(v, dict) else v for k, v in res.items()},
              open(OUT + "table7_demand.json", "w"), indent=1, default=float)
    print(name, int(r.nobs), {k: (round(r.params[k], 4), round(r.tstats[k], 2)) for k in exog[:3]}, flush=True)
    return r


# ------------------------------------------------------------------ sample
D = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=COLS) for y in range(2016, 2026)])
D = D[D.date <= "2025-08-29"]
ALLDAYS = pd.to_datetime(D.date.unique())
D = D[~D.no_report]
D["prc_prev"] = D.prc / np.exp(D.r_cc_prev)
D = D[(D.prc_prev > 5) & D.mid_q.notna() & D.adv20.notna()]
D = D.sort_values(["permno", "date"])
D["dow"] = D.date.dt.dayofweek
D["exp_day"] = D.date.isin(set(D.loc[D.is_exp, "date"].unique()))
D["auc_bp"] = wins(D.auc_proxy * 1e4)
D["on_bp"] = wins(D.r_on * 1e4)
D["abs_auc"] = D.auc_bp.abs()
D["lmcap"] = np.log(D.dlycap)
D["lmcap_l"] = D.groupby("permno").lmcap.shift(1)
D["ladv"] = np.log(D.adv20)
D["hs_bp"] = D.hs_rel * 1e4
D["shvol20"] = D.groupby("permno").dlyvol.transform(lambda x: x.shift(1).rolling(20, min_periods=10).mean())

F = D[((D.dow == 4) | D.exp_day) & ~D.date.isin(EARLY)].copy()
F["gi"] = F.gam_int.where(F.is_exp, 0)  # missing when gamma cannot be measured
F["gir"] = 0.0
F.loc[F.is_exp, "gir"] = F[F.is_exp].groupby("date").gi.rank(pct=True)
F["expx"] = F.is_exp.astype(float)
F["exp_gir"] = F.expx * F.gir
F["size_dec"] = F.groupby("date").dlycap.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
F["liq_dec"] = F.groupby("date").adv20.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))

# placebo strike and its open interest: next expiration's max-OI strike on Fridays without expiring options
link = pd.read_parquet(R + "link_om_crsp.parquet")
link = link[link.score == 1]  # WRDS OptionMetrics-CRSP link: score 1 (best) to 6 (worst)
for c in ["sdate", "edate"]:
    link[c] = pd.to_datetime(link[c])
link["secid"] = link.secid.astype("float64")
G = []
for y in range(2016, 2026):
    g = pd.read_parquet(R + f"om_friday_nextgrid_{y}.parquet")
    g["secid"] = g.secid.astype("float64")
    g["date"] = pd.to_datetime(g.date)
    for c in ["k", "oi_c", "oi_p"]:
        g[c] = g[c].astype("float64")
    g["oi_t"] = g.oi_c + g.oi_p
    i = g.groupby(["secid", "date"]).oi_t.idxmax()
    G.append(g.loc[i.values, ["secid", "date", "k", "oi_t"]].rename(columns={"k": "k_next", "oi_t": "oi_next"}))
G = pd.concat(G).merge(link[["secid", "permno", "sdate", "edate"]], on="secid")
G = G[(G.date >= G.sdate) & (G.date <= G.edate)].sort_values("oi_next", ascending=False)
G = G.drop_duplicates(["permno", "date"])
F = F.merge(G[["permno", "date", "k_next", "oi_next"]], on=["permno", "date"], how="left")
plc = F.optionable & ~F.is_exp
F["kstar"] = np.where(F.is_exp, F.k_maxoi, np.where(plc, F.k_next, np.nan))
F["oi_k"] = np.where(F.is_exp, F.oi_maxk, np.where(plc, F.oi_next, np.nan))
F["prev_close"] = F.prc / np.exp(F.r_cc_prev)
F["adist_prev"] = (F.prev_close - F.kstar).abs() / F.kstar * 1e4
F["adist_close"] = (F.prc - F.kstar).abs() / F.kstar * 1e4
F["pin10"] = (F.adist_close <= 10).astype(float)
F["pin25"] = (F.adist_close <= 25).astype(float)
F["toward_bp"] = F.adist_prev - F.adist_close  # positive = closer to K* at the close than at the previous close

res = {}
# ------------------------------------------------------------------ pinning sample, as in 08 section A
S = F[F.kstar.notna() & (F.adist_prev <= 200) & F.shvol20.gt(0)].copy()
S["oi_int"] = S.oi_k * 100 / S.shvol20
S["oir"] = S.groupby("date").oi_int.rank(pct=True)
S["exp_oir"] = S.expx * S.oir
S["dbin"] = (S.adist_prev // 10).clip(upper=19).astype(int)
S["vterc"] = S.groupby("date").vol20.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
S["dv"] = S.dbin.astype(str) + "_" + S.vterc.astype(str)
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
    a = pd.read_parquet(R + f"om_adjusted_{y}.parquet")
    for c in ["secid", "oi_all", "oi_adj"]:
        a[c] = a[c].astype("float64")
    a["exdate"] = pd.to_datetime(a.exdate)
    A.append(a)
P = pd.concat(P)
A = pd.concat(A)
# pos = trading sessions before expiration (0 = expiration day, 1 = E-1, ...), from the CRSP calendar
SESS = pd.Series(range(len(ALLDAYS)), index=pd.DatetimeIndex(ALLDAYS).sort_values())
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
Dm = Dm[(Dm.exdate >= Dm.sdate) & (Dm.exdate <= Dm.edate)].drop_duplicates(["permno", "exdate"])
Dm = Dm.rename(columns={"exdate": "date"})[["permno", "date", "d_oi", "d_iv", "d_iv_rel_all", "adj_share", "adj_k",
                                              "k_path"]]
S = S.merge(Dm, on=["permno", "date"], how="left")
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
# volatility at K* rose relative to the market suggests end-user buying, i.e. dealers short gamma at K*.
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
    run(res, f"D_{dep}_buy_sell", dep, ["oir", "buy", "sell", "oir_buy", "oir_sell"] + DV, T)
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
ev = pd.concat([spx[["permno", sc]].rename(columns={sc: "ev"}), spx[["permno", ec]].rename(columns={ec: "ev"})])
ev["ev"] = pd.to_datetime(ev.ev)
ev["permno"] = ev.permno.astype("int64")
S["permno"] = S.permno.astype("int64")
# an S&P 500 addition or deletion effective within 4 calendar days after the close (the close is the rebalance)
m = S[["permno", "date"]].merge(ev, on="permno")
m = m[(m.ev > m.date) & (m.ev <= m.date + pd.Timedelta(days=4))]
flag = set(zip(m.permno, m.date))
S["idx_event"] = [(p, d) in flag for p, d in zip(S.permno, S.date)]
# Russell reconstitution: last Friday of June
rus = S.date[(S.date.dt.month == 6) & (S.date.dt.dayofweek == 4) & (S.date.dt.day >= 24)].unique()
S["russell"] = S.date.isin(rus)
S["adj_bad"] = S.is_exp & ((S.adj_share > 0.10) | (S.adj_k == True))
res["exclusion_counts"] = {"idx_event": int(S.idx_event.sum()), "russell_days": int(len(rus)),
                           "adj_bad": int(S.adj_bad.sum())}
print(res["exclusion_counts"], flush=True)
X = ["expx", "oir", "exp_oir"] + DV
run(res, "E_pin25_no_adjusted", "pin25", X, S[~S.adj_bad])
run(res, "E_pin25_no_index_events", "pin25", X, S[~S.idx_event & ~S.russell])
run(res, "E_pin25_all_exclusions", "pin25", X, S[~S.adj_bad & ~S.idx_event & ~S.russell])
# closing-move gradient among optionable stocks, same exclusions
F["permno"] = F.permno.astype("int64")
F = F.merge(S[["permno", "date", "adj_bad", "idx_event"]], on=["permno", "date"], how="left")
F["adj_bad"] = F.adj_bad.fillna(False).astype(bool)
mF = F[["permno", "date"]].merge(ev, on="permno")
mF = mF[(mF.ev > mF.date) & (mF.ev <= mF.date + pd.Timedelta(days=4))]
flagF = set(zip(mF.permno, mF.date))
F["idx_event"] = [(p, d) in flagF for p, d in zip(F.permno, F.date)]
F["russell"] = F.date.isin(rus)
XB = ["expx", "exp_gir"] + CTRL
keep = F.optionable & ~F.idx_event & ~F.russell
run(res, "E_abs_auc_optionable_no_index_events", "abs_auc", XB, F[keep])
json.dump({k: {kk: vv for kk, vv in v.items() if kk != "cov"} if isinstance(v, dict) else v for k, v in res.items()},
          open(OUT + "table7_demand.json", "w"), indent=1, default=float)
print("done", flush=True)
