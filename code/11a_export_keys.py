"""Step 11a - Export the July-December 2022 expiring stock-days and their max-OI strikes for the Cboe check.

Builds the pinning sample exactly as 10_demand_tests.py (its code up to the demand-group block is executed here),
attaches the OptionMetrics ticker in force on each date, and writes
  ~/essay_data/cboe/frame_2022h2.parquet  (treated and placebo stock-days, all regressors)
  ~/essay_data/cboe/keys_2022h2.csv       (ticker, expiration date, K*, OI at K*) for the treated stock-days
"""
import hashlib
import os

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "10_demand_tests.py")).read()
head = src[:src.index('res["demand_groups"]')].replace('"table7_demand.json"', '"table8_cboe_tmp.json"')
exec(compile(head, "10_demand_tests_head", "exec"))

import wrds  # noqa: E402

W = os.path.expanduser("~/essay_data/cboe/")
os.makedirs(W, exist_ok=True)
db = wrds.Connection(wrds_username=os.environ.get("WRDS_USERNAME"))
nm = db.raw_sql("select secid, effect_date, ticker from optionm.secnmd")
nm["secid"] = nm.secid.astype("float64")
nm["effect_date"] = pd.to_datetime(nm.effect_date)
X = S[(S.date >= "2022-07-01") & (S.date <= "2022-12-30")].copy()
X = X.merge(link[["secid", "permno", "sdate", "edate"]], on="permno", how="left")
X = X[(X.date >= X.sdate) & (X.date <= X.edate)].drop_duplicates(["permno", "date"]).sort_values("date")
X = pd.merge_asof(X, nm.sort_values("effect_date"), left_on="date", right_on="effect_date", by="secid",
                  direction="backward")
X.to_parquet(W + "frame_2022h2.parquet")
K = X[X.is_exp][["ticker", "date", "kstar", "oi_k"]].copy()
K["date"] = K.date.dt.strftime("%Y%m%d")
K.to_csv(W + "keys_2022h2.csv", index=False)
blocks = []  # compact key string read by 11, in the order in which 11b and 12 decode the codes
for t, g in X[X.is_exp].groupby("ticker", sort=True):
    blocks.append(t + ":" + ",".join(f"{d:%m%d}={k:g}" for d, k in zip(g.date, g.kstar)))
keys = "|".join(blocks)
open(W + "keys.txt", "w").write(keys)
print("keys md5", hashlib.md5(keys.encode()).hexdigest(), len(keys))
print("saved", X.shape, K.shape, flush=True)
