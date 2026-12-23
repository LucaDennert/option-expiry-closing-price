"""Step 12 - Calibrate the dealer-position proxy on Cboe signed volume, then test it once out of sample.

Plan fixed before any result was computed: results/calibration_plan.md.
Inputs: the pinning sample of 10_demand_tests.py (its code up to the demand-group block is executed here),
        ~/essay_data/raw/om_kstar_path_YYYY.parquet (09), om_near_iv_YYYY.parquet (12a),
        ~/essay_data/cboe/frame_2022h2.parquet (11a) and codes.txt (11).
Output: ~/essay_data/results/table9_calibration.json
"""
import hashlib
import json
import os

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "10_demand_tests.py")).read()
head = src[:src.index('res["demand_groups"]')].replace('"table7_demand.json"', '"table9_tmp.json"')
exec(compile(head, "10_demand_tests_head", "exec"))

R = os.path.expanduser("~/essay_data/raw/")
W = os.path.expanduser("~/essay_data/cboe/")
OUT = os.path.expanduser("~/essay_data/results/")
out = {}

# ------------------------------------------------------------------ candidate (c): calls vs puts in the OI added
Pc = P.copy()
Pc["oi"] = Pc.oi.astype("float64")
C = Pc.pivot_table(index=["secid", "exdate", "date", "pos"], columns="cp_flag", values="oi", aggfunc="sum").reset_index()
c_end = C[C.pos == 0][["secid", "exdate", "C", "P"]].rename(columns={"C": "c_end", "P": "p_end"})
c_beg = C[C.pos == 5][["secid", "exdate", "C", "P"]].rename(columns={"C": "c_beg", "P": "p_beg"})
CC = c_end.merge(c_beg, on=["secid", "exdate"])
CC["call_tilt"] = ((CC.c_end - CC.c_beg) > (CC.p_end - CC.p_beg)).astype(float)
CC.loc[CC[["c_end", "c_beg", "p_end", "p_beg"]].isna().any(axis=1), "call_tilt"] = np.nan  # a missing side is not zero

# ------------------------------------------------------------------ candidate (d): IV change of strikes within 5%
N = []
for y in range(2016, 2026):
    n = pd.concat([pd.read_parquet(R + f"om_near_iv_{lab}{y}.parquet") for lab in ("", "jan_")])
    n["secid"] = n.secid.astype("float64")
    n["iv_near"] = n.iv_near.astype("float64")
    n["date"] = pd.to_datetime(n.date)
    n["exdate"] = pd.to_datetime(n.exdate)
    N.append(n)
N = pd.concat(N)
# trading sessions before expiration; implied volatility is not reported on the expiration day itself (1 = E-1, 6 = E-6)
N["pos"] = SESS.reindex(N.exdate).values - SESS.reindex(N.date).values
n_end = N[N.pos == 1][["secid", "exdate", "iv_near"]].rename(columns={"iv_near": "ivn_end"})
n_beg = N[N.pos == 6][["secid", "exdate", "iv_near"]].rename(columns={"iv_near": "ivn_beg"})
NN = n_end.merge(n_beg, on=["secid", "exdate"])
NN["d_ivn"] = NN.ivn_end - NN.ivn_beg

# attach (c) and (d) to the treated stock-days through the OptionMetrics-CRSP link
E = CC.merge(NN[["secid", "exdate", "d_ivn"]], on=["secid", "exdate"], how="outer").merge(lk, on="secid")
E = E[(E.exdate >= E.sdate) & (E.exdate <= E.edate)].drop_duplicates(["permno", "exdate", "secid"])
E = E.rename(columns={"exdate": "date"})[["permno", "date", "secid", "call_tilt", "d_ivn"]]
T = S[S.is_exp].merge(E, on=["permno", "date", "secid"], how="left", validate="one_to_one")
T["d_ivn_rel"] = T.d_ivn - T.groupby("date").d_ivn.transform("median")  # median of the pinning sample, as for (b)
T["built"] = (T.d_oi > 0.10).astype(float)
T["sig_a"] = T.built
T["sig_b"] = T.built * (T.d_iv_rel > 0).astype(float)
T["sig_c"] = T.built * T.call_tilt
T["sig_d"] = (T.d_ivn_rel > 0).astype(float)
for s, need in [("sig_b", "d_iv_rel"), ("sig_c", "call_tilt"), ("sig_d", "d_ivn_rel")]:
    T.loc[T[need].isna(), s] = np.nan
T.loc[T.d_oi.isna(), ["sig_a", "sig_b", "sig_c"]] = np.nan

# ------------------------------------------------------------------ calibration on Cboe signed volume (Jul-Dec 2022)
X = pd.read_parquet(W + "frame_2022h2.parquet")
XT = X[X.is_exp].copy()
order = []
for t, g in XT[["ticker"]].groupby("ticker", sort=True):
    order += list(g.index)
blocks = [t + ":" + ",".join(f"{d:%m%d}={k:g}" for d, k in zip(g.date, g.kstar)) for t, g in XT.groupby("ticker", sort=True)]
assert "|".join(blocks) == open(W + "keys.txt").read(), "keys.txt does not come from this frame"
khash, codes = open(W + "codes.txt").read().split()
assert khash == hashlib.md5(open(W + "keys.txt").read().encode()).hexdigest(), "codes were built from other keys"
assert len(codes) == len(order) == len(XT)
alpha = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
dec = pd.DataFrame({"v": [alpha.index(ch) if ch != "Z" else np.nan for ch in codes]}, index=order)
XT = XT.join(dec)
XT["cq"] = (XT.v % 6) // 2 - 1
cal = XT[XT.v.notna() & (XT.cq != 0)][["permno", "date", "cq"]].merge(T, on=["permno", "date"])
cal["cust_buy"] = (cal.cq > 0).astype(float)
rng = np.random.default_rng(21048)


def bacc(s, y, w):
    return (np.sum(w * y * s) / np.sum(w * y) + 1 - np.sum(w * (1 - y) * s) / np.sum(w * (1 - y))) / 2


ba = {}
for s in ["sig_a", "sig_b", "sig_c", "sig_d"]:
    d = cal[cal[s].notna()]
    tpr = d[d.cust_buy == 1][s].mean()
    tnr = 1 - d[d.cust_buy == 0][s].mean()
    ba[s] = {"n": int(len(d)), "balanced_accuracy": float((tpr + tnr) / 2), "tpr": float(tpr), "tnr": float(tnr),
             "share_predicted_buy": float(d[s].mean())}
    # standard error by bootstrap over stocks: 1,000 draws of whole stocks with replacement
    st = pd.factorize(d.permno)[0]
    sv, yv, m = d[s].values, d.cust_buy.values, st.max() + 1
    bs = [bacc(sv, yv, np.bincount(rng.integers(0, m, m), minlength=m)[st]) for _ in range(1000)]
    ba[s]["se_bootstrap"] = float(np.std(bs, ddof=1))
out["calibration"] = ba
cm = cal.dropna(subset=["sig_a", "sig_b", "sig_c", "sig_d"])  # the same expirations for the four candidates
out["common_sample"] = {"n": int(len(cm)), **{s: float((cm[cm.cust_buy == 1][s].mean() + 1 - cm[cm.cust_buy == 0][s].mean()) / 2)
                                              for s in ba}}
best = max(ba, key=lambda s: ba[s]["balanced_accuracy"])
out["chosen"] = best if ba[best]["balanced_accuracy"] > 0.55 else None
print(json.dumps(out, indent=1), flush=True)

# ------------------------------------------------------------------ one out-of-sample test, if a proxy was chosen
if out["chosen"]:
    s = out["chosen"]
    O = T[~((T.date >= "2022-07-01") & (T.date <= "2022-12-30"))].copy()
    O = O[O[s].notna()]
    O["sig"] = O[s]
    O["oir_sig"] = O.oir * O.sig
    out["test_sample"] = {"n": int(len(O)), "share_signal": float(O.sig.mean())}
    for dep in ["pin25", "pin10"]:
        d = O.dropna(subset=[dep, "oir", "sig"]).set_index(["permno", "date"])
        ex = ["oir", "sig", "oir_sig"] + [c for c in DV if d[c].abs().sum() > 0]
        cl = pd.DataFrame({"stock": d.index.get_level_values(0).astype("int64"),
                           "day": pd.factorize(d.index.get_level_values(1))[0]}, index=d.index)
        r = PanelOLS(d[dep], d[ex], entity_effects=True, time_effects=True).fit(cov_type="clustered", clusters=cl)
        out[f"test_{dep}"] = {"nobs": int(r.nobs), "params": {k: float(r.params[k]) for k in ["oir", "sig", "oir_sig"]},
                              "t": {k: float(r.tstats[k]) for k in ["oir", "sig", "oir_sig"]}}
        print(dep, out[f"test_{dep}"], flush=True)
json.dump(out, open(OUT + "table9_calibration.json", "w"), indent=1, default=float)
print("DONE", flush=True)
