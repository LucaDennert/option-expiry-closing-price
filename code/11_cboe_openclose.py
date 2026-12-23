"""Step 11 - Cboe Open-Close Volume Summary (C1, 1-minute files, July-December 2022): local processing.

The Cboe files are licensed to the author and are not in the repository. Input folder (DataShop SFTP download):
  daily/     Cboe_OpenClose_YYYY-MM-DD_HH_MM_*.csv.gz  the last file of each trading day (16:59; earlier on the early
             close of 25 November); the files are cumulative within the day, so it holds the day's totals
  intraday/  the 15:00-16:09 one-minute files of the six monthly expirations (not used in the paper)
Steps
  1. daily flows per stock-option series: volume by origin (customer, professional customer, firm, broker-dealer)
     x open/close x buy/sell, and market-maker buys and sells (standard series of single stocks, all maturities;
     only the strikes listed in the keys are kept)
  2. per series and expiration: market makers' net position cumulated from the first observation in the window
     to E-1; customers' opening buys minus opening sells over the last five trading days (E-5..E-1)
  3. match to the max-OI strikes exported by 11a (calls + puts at K*) and encode, per expiration, the sign of the
     market makers' position (5 classes), the sign of the customers' net opening flow (3) and whether the series
     was first observed after 6 July 2022 (2) as one character; the code string is copied to WRDS for 11b
Usage: python 11_cboe_openclose.py <cboe_folder> <keys.txt>
"""
import glob
import hashlib
import re
import sys

import numpy as np
import pandas as pd

ROOT, KEYS = sys.argv[1], sys.argv[2]


def side(d, pfx, act):
    return d[[c for c in d.columns if c.startswith(pfx) and c.endswith(act + "_vol")]].sum(axis=1)


# keys.txt: TICKER:MMDD=K,...|..., in the order produced on WRDS
keytext = open(KEYS).read()
rows = []
for blk in keytext.split("|"):
    t, rest = blk.split(":", 1)
    for it in rest.split(","):
        dd, kk = it.split("=")
        rows.append((t, int("2022" + dd), round(float(kk), 3)))
KEY = pd.DataFrame(rows, columns=["und", "exp", "K"])

# 1. daily flows
out = []
files = sorted(glob.glob(ROOT + "/daily/*.csv.gz"))
dates = [re.search(r"(\d{4}-\d{2}-\d{2})", f).group(1) for f in files]
assert len(set(dates)) == len(dates), "more than one file for the same day"
for f, date in zip(files, dates):
    d = pd.read_csv(f)
    d = d[(d.security_type == 1) & (d.series_type == "S")].rename(columns={"underlying": "und", "expiration_date": "exp"})
    d["K"] = d.strike_price.round(3)
    d = d.merge(KEY.drop_duplicates(), on=["und", "exp", "K"])
    assert not d.duplicated(["und", "exp", "K", "call_or_put"]).any(), f"duplicated series on {date}"
    r = pd.DataFrame({"date": date, "und": d.und, "exp": d.exp, "K": d.K, "cp": d.call_or_put})
    for who, p in [("cu", "cust_"), ("pc", "procust_"), ("fi", "firm_"), ("bd", "bd_")]:
        for a in ["open_buy", "open_sell", "close_buy", "close_sell"]:
            r[f"{who}_{a}"] = side(d, p, "_" + a)
    r["mm_net"] = d.mm_buy_vol - d.mm_sell_vol
    out.append(r)
D = pd.concat(out, ignore_index=True)
D["date"] = pd.to_datetime(D.date)
D["expd"] = pd.to_datetime(D.exp.astype(str))
days = np.unique(pd.to_datetime(dates).values)
cal = pd.bdate_range("2022-07-01", "2022-12-30").difference(
    pd.to_datetime(["2022-07-04", "2022-09-05", "2022-11-24", "2022-12-26"]))
missing = cal.difference(pd.DatetimeIndex(days))
assert len(missing) == 0, f"missing daily files: {list(missing.date)}"
D["td"] = np.searchsorted(days, D.expd.values) - np.searchsorted(days, D.date.values)

# 2. per series
D["cust_open_net"] = (D.cu_open_buy + D.pc_open_buy) - (D.cu_open_sell + D.pc_open_sell)
k = ["und", "exp", "K", "cp"]
pre, wk = D[D.td >= 1], D[(D.td >= 1) & (D.td <= 5)]
S = pd.concat([pre.groupby(k).mm_net.sum().rename("mm_cum_pre"),
               wk.groupby(k).cust_open_net.sum().rename("cust_open_wk"),
               D.groupby(k).date.min().rename("first_seen")], axis=1).reset_index()
S["K"] = S.K.round(3)
A = S.groupby(["und", "exp", "K"]).agg(mm_cum_pre=("mm_cum_pre", "sum"), cust_open_wk=("cust_open_wk", "sum"),
                                       first_seen=("first_seen", "min")).reset_index()

# 3. match and encode
M = KEY.merge(A, on=["und", "exp", "K"], how="left")
alpha = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def code(r):
    if pd.isna(r.mm_cum_pre):
        return "Z"
    m = r.mm_cum_pre
    mq = 0 if m == 0 else ((2 if m >= 50 else 1) if m > 0 else (-2 if m <= -50 else -1))
    cq = int(np.sign(r.cust_open_wk))
    cov = int(r.first_seen > pd.Timestamp("2022-07-06"))
    return alpha[(mq + 2) * 6 + (cq + 1) * 2 + cov]


s = "".join(code(r) for r in M.itertuples())
open("codes.txt", "w").write(hashlib.md5(keytext.encode()).hexdigest() + " " + s)  # 11b checks the hash of the keys
print(len(s), "matched", M.mm_cum_pre.notna().sum(), "md5", hashlib.md5(s.encode()).hexdigest())
