"""Step 11b - Cboe Open-Close check (C1, July-December 2022) of the demand proxy and of pinning by dealer position.

Input: ~/essay_data/cboe/frame_2022h2.parquet (11a) and codes.txt (11, one character per treated stock-day in the
order of keys_2022h2.csv grouped by ticker): market makers' net position at K* (5 classes), sign of customers' net
opening flow at K* over E-5..E-1. The market makers' figure is a cumulated flow on one exchange, not an inventory.
Output: ~/essay_data/results/table8_cboe.json (Table 9 of the paper)
"""
import hashlib
import json
import os
import warnings

import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS

warnings.filterwarnings("ignore")
W = os.path.expanduser("~/essay_data/cboe/")
OUT = os.path.expanduser("~/essay_data/results/")
X = pd.read_parquet(W + "frame_2022h2.parquet")
T = X[X.is_exp].copy()
order = []
for t, g in T[["ticker"]].groupby("ticker", sort=True):
    order += list(g.index)
blocks = [t + ":" + ",".join(f"{d:%m%d}={k:g}" for d, k in zip(g.date, g.kstar)) for t, g in T.groupby("ticker", sort=True)]
assert "|".join(blocks) == open(W + "keys.txt").read(), "keys.txt does not come from this frame"
khash, codes = open(W + "codes.txt").read().split()
assert khash == hashlib.md5(open(W + "keys.txt").read().encode()).hexdigest(), "codes were built from other keys"
assert len(codes) == len(order) == len(T)
alpha = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
dec = pd.DataFrame({"v": [alpha.index(ch) if ch != "Z" else np.nan for ch in codes]}, index=order)
dec["mq"] = dec.v // 6 - 2
dec["cq"] = (dec.v % 6) // 2 - 1
T = T.join(dec[["mq", "cq"]])
T = T[T.mq.notna()].copy()
T["mm_long"] = (T.mq > 0).astype(float)
T["mm_short"] = (T.mq < 0).astype(float)
T["oir_mmlong"] = T.oir * T.mm_long
T["cust_buy"] = (T.cq > 0).astype(float)
T["built"] = (T.d_oi > 0.10).astype(float)
T["iv_up"] = (T.d_iv_rel > 0).astype(float)
T["proxy_buy"] = T.built * T.iv_up
T["proxy_sell"] = T.built * (1 - T.iv_up)
res = {"n_matched": int(len(T)), "share_mm_long": float(T.mm_long.mean()), "share_mm_short": float(T.mm_short.mean())}

# Panel A: does the proxy predict the direction of customer opening flow? (expirations with non-zero flow)
V = T[T.d_oi.notna() & T.d_iv_rel.notna() & (T.cq != 0)]
res["panelA"] = {"n": int(len(V)),
                 "custbuy_proxybuy": float(V[V.proxy_buy == 1].cust_buy.mean()), "n_proxybuy": int(V.proxy_buy.sum()),
                 "custbuy_proxysell": float(V[V.proxy_sell == 1].cust_buy.mean()), "n_proxysell": int(V.proxy_sell.sum()),
                 "custbuy_ivup": float(V[V.iv_up == 1].cust_buy.mean()), "custbuy_ivdown": float(V[V.iv_up == 0].cust_buy.mean()),
                 "custbuy_built": float(V[V.built == 1].cust_buy.mean()), "custbuy_notbuilt": float(V[V.built == 0].cust_buy.mean())}

# Panel B: pinning and market makers' net position at K*
DV = [c for c in T.columns if c.startswith("dv_")]


def run(name, dep, exog, df, entity=True):
    d = df.dropna(subset=[dep] + exog).copy()
    ex = [c for c in exog + DV if d[c].abs().sum() > 0]
    d = d.set_index(["permno", "date"])
    cl = pd.DataFrame({"stock": d.index.get_level_values(0).astype("int64"),
                       "day": pd.factorize(d.index.get_level_values(1))[0]}, index=d.index)
    r = PanelOLS(d[dep], d[ex], entity_effects=entity, time_effects=True).fit(cov_type="clustered", clusters=cl)
    res[name] = {"nobs": int(r.nobs), "params": {k: float(r.params[k]) for k in exog},
                 "t": {k: float(r.tstats[k]) for k in exog}}
    print(name, int(r.nobs), {k: (round(r.params[k], 4), round(r.tstats[k], 2)) for k in exog}, flush=True)


for dep in ["pin25", "pin10"]:
    run(f"{dep}_mmlong", dep, ["oir", "mm_long", "oir_mmlong"], T)
    run(f"{dep}_mmlong_dateFE", dep, ["oir", "mm_long", "oir_mmlong"], T, entity=False)
json.dump(res, open(OUT + "table8_cboe.json", "w"), indent=1, default=float)
print(json.dumps(res["panelA"], indent=1))
