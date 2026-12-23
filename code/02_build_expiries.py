"""Step 2 - Build stock-expiration variables from OptionMetrics.

For every underlying and expiration date:
  * open interest by strike at the close before expiration (OptionMetrics reports OI with a one-day lag,
    so the value on the expiration date is the previous close),
  * Black-Scholes gamma with one trading day to expiry, recomputed because OptionMetrics leaves gamma missing
    on the expiration day,
  * expiring dollar gamma for a 1% move, max-OI strike, nearest strike.
Output: ~/essay_data/proc/strikes_exp_YYYY.parquet and expiry_level_YYYY.parquet
"""
import os
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
R = os.path.expanduser("~/essay_data/raw/")
P = os.path.expanduser("~/essay_data/proc/")
T1 = 1 / 252  # one trading day to expiry


DAYS = pd.concat([pd.read_parquet(R + f"crsp_dsf_{y}.parquet", columns=["date"]) for y in range(2015, 2026)]).date
DAYS = pd.DatetimeIndex(pd.to_datetime(DAYS.drop_duplicates())).sort_values()
SESS = pd.Series(range(len(DAYS)), index=DAYS)  # trading sessions


def bs_gamma(S, K, sig, T=T1):
    sq = sig * np.sqrt(T)
    d1 = (np.log(S / K) + 0.5 * sig ** 2 * T) / sq
    return np.exp(-0.5 * d1 ** 2) / np.sqrt(2 * np.pi) / (S * sq)


def build_year(y):
    s = pd.read_parquet(R + f"om_nearexp_strikes_{y}.parquet")
    for c in ["secid", "k", "oi", "iv", "am"]:
        s[c] = s[c].astype("float64")
    s["date"] = pd.to_datetime(s.date)
    s["exdate"] = pd.to_datetime(s.exdate)
    s["on_e"] = s.date == s.exdate  # otherwise the row is from the previous trading session

    sec = pd.read_parquet(R + "om_securd.parquet")[["secid", "issue_type"]]
    sec["secid"] = sec.secid.astype("float64")
    s = s.merge(sec, on="secid", how="left")
    s = s[s.issue_type == "0"]  # common stocks only

    key3 = ["secid", "exdate", "k"]
    # Open interest: the report of the expiration day only (= position at the previous close). Zeros are zeros; the
    # previous report is never used in its place. It is kept only to count how often the first version's rule differed.
    e0 = s[s.on_e].pivot_table(index=key3, columns="cp_flag", values="oi", aggfunc="sum")
    e0 = e0.rename(columns={"C": "oi_c", "P": "oi_p"})
    e1 = s[~s.on_e]
    iv1 = e1.groupby(key3).iv.mean().rename("iv")
    oi1 = e1.pivot_table(index=key3, columns="cp_flag", values="oi", aggfunc="sum")
    oi1 = oi1.rename(columns={"C": "oi_c1", "P": "oi_p1"})
    g = e0.join(oi1, how="outer").join(iv1, how="left").sort_index().reset_index()
    g["reported"] = g.oi_c.notna() | g.oi_p.notna()
    old = sum(g[c].where(g[c] > 0).fillna(g[c + "1"]).fillna(0) for c in ["oi_c", "oi_p"])
    g["oi_old"] = old
    g = g.drop(columns=["oi_c1", "oi_p1"]).fillna({"oi_c": 0, "oi_p": 0})
    px = pd.read_parquet(R + f"om_secprd_{y}.parquet")[["secid", "date", "close", "cfadj"]]
    px["secid"] = px.secid.astype("float64")
    px["date"] = pd.to_datetime(px.date)
    px["close"] = px.close.astype("float64").abs()
    px = px.sort_values(["secid", "date"])
    px["cfadj"] = px.cfadj.astype("float64")
    px["i"] = SESS.reindex(px.date).values
    gp = px.groupby("secid")
    near = (px.i - gp.i.shift(1)) == 1  # the previous record must be the previous trading session
    px["prev_date"] = gp.date.shift(1).where(near)
    px["prev_close"] = (gp.close.shift(1) * gp.cfadj.shift(1) / px.cfadj).where(near)  # in the units of the expiration day
    px = px.rename(columns={"date": "exdate", "prev_close": "S"})
    g = g.merge(px[["secid", "exdate", "prev_date", "S"]], on=["secid", "exdate"], how="left")
    g = g[g.S > 0]

    # implied volatility: the contract's own, else the median IV of strikes within +-10% of spot
    atm = g[(g.k / g.S).between(0.9, 1.1)].groupby(["secid", "exdate"]).iv.median().rename("iv_atm")
    g = g.merge(atm, on=["secid", "exdate"], how="left")
    g["sig"] = g.iv.fillna(g.iv_atm).clip(0.05, 3.0)
    g["gam"] = bs_gamma(g.S, g.k, g.sig)
    g["dg_c"] = g.gam * g.oi_c * 100 * g.S ** 2 * 0.01  # dollar gamma for a 1% move
    g["dg_p"] = g.gam * g.oi_p * 100 * g.S ** 2 * 0.01
    g["oi_t"] = g.oi_c + g.oi_p
    g["dg30"] = bs_gamma(g.S, g.k, 0.30) * g.oi_t * 100 * g.S ** 2 * 0.01  # same volatility for every stock
    g["oi_cov"] = g.oi_t.where(g.sig.notna(), 0)  # implied volatility own or imputed from the near-the-money median
    g["oi_iv"] = g.oi_t.where(g.iv.notna(), 0)     # implied volatility observed for that strike
    g.to_parquet(P + f"strikes_exp_{y}.parquet", index=False)

    key = ["secid", "exdate"]
    g["adiff"] = (g.k - g.S).abs()
    imax = g.groupby(key).oi_t.idxmax()
    inear = g.groupby(key).adiff.idxmin()
    e = g.groupby(key).agg(
        S=("S", "first"), prev_date=("prev_date", "first"), n_k=("k", "size"), oi_tot=("oi_t", "sum"),
        dg_c=("dg_c", "sum"), dg_p=("dg_p", "sum"), sig_atm=("iv_atm", "first"),
        dg30=("dg30", "sum"), oi_cov=("oi_cov", "sum"), oi_iv=("oi_iv", "sum"), reported=("reported", "max"), oi_old=("oi_old", "sum"),
    )
    e["k_maxoi"] = g.loc[imax.values, "k"].values
    e["oi_maxk"] = g.loc[imax.values, "oi_t"].values
    e["sh_maxoi"] = e.oi_maxk / e.oi_tot.clip(lower=1)
    e["k_old"] = g.loc[g.groupby(key).oi_old.idxmax().values, "k"].values  # strike chosen by the first version's rule
    e["gam_ok"] = e.oi_cov >= 0.9 * e.oi_tot  # enough implied volatilities to measure gamma
    e["k_near"] = g.loc[inear.values, "k"].values
    e = e.reset_index()
    typ = s.groupby(key).ei.agg(lambda x: x.dropna().iloc[0] if x.notna().any() else "std").rename("ei")
    e = e.merge(typ.reset_index(), on=key, how="left")
    e = e[(e.oi_tot > 0) | (~e.reported & (e.oi_old > 0))]  # listed chains without open interest are not expirations
    e.to_parquet(P + f"expiry_level_{y}.parquet", index=False)
    return len(g), len(e)


if __name__ == "__main__":
    os.makedirs(P, exist_ok=True)
    for y in range(2016, 2026):
        print(y, build_year(y))
