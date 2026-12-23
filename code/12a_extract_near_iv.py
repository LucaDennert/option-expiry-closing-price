"""Step 12a - Implied volatility of the expiring strikes within +/-5% of K* on the 10 days before expiration.

Candidate (d) of the proxy calibration (12_proxy_calibration.py): the change in the average implied volatility of the
strikes near K*, instead of K* alone. Same K* definition as 09_extract_demand.py.
Output: ~/essay_data/raw/om_near_iv_YYYY.parquet and om_near_iv_jan_YYYY.parquet, the latter with the December sessions of
early January expirations (secid, date, exdate, iv_near = mean IV of calls and puts
with strike within 5% of K*, n = number of contracts)
"""
import os
import sys
import time
import traceback

import wrds

OUT = os.path.expanduser("~/essay_data/raw")
LOG = os.path.expanduser("~/essay_data/extract12.log")
JAN_ONLY = "--january" in sys.argv


def log(msg):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S") + " " + msg + "\n")


def main():
    db = wrds.Connection(wrds_username=os.environ.get("WRDS_USERNAME"))
    for y in range(2016, 2026):
        kstar = f"""with e as (select secid, exdate, strike_price, sum(open_interest) oi
                               from optionm.opprcd{y}
                               where date = exdate and open_interest > 0
                               group by 1, 2, 3),
                         k as (select distinct on (secid, exdate) secid, exdate, strike_price
                               from e order by secid, exdate, oi desc, strike_price)"""
        if not JAN_ONLY:
            q = f"""{kstar}
                    select o.secid, o.date, o.exdate, avg(o.impl_volatility) iv_near, count(o.impl_volatility) n
                    from optionm.opprcd{y} o join k
                      on o.secid = k.secid and o.exdate = k.exdate
                     and o.strike_price between 0.95 * k.strike_price and 1.05 * k.strike_price
                    where o.exdate - o.date between 0 and 10 and o.impl_volatility is not null
                    group by 1, 2, 3"""
            df = db.raw_sql(q)
            df.to_parquet(os.path.join(OUT, f"om_near_iv_{y}.parquet"), index=False)
            log(f"near_iv {y} rows={len(df)}")
        # expirations in the first days of January: the sessions of late December are in the previous year's table
        jan = f"and date <= DATE '{y}-01-12'"
        k = db.raw_sql(kstar.replace("where date = exdate", "where date = exdate " + jan) + " select * from k")
        w = db.raw_sql(f"""select secid, date, exdate, strike_price, sum(impl_volatility) s, count(impl_volatility) n
                           from optionm.opprcd{y - 1}
                           where date >= DATE '{y - 1}-12-20' and exdate between DATE '{y}-01-01' and DATE '{y}-01-12'
                             and exdate - date <= 10 and impl_volatility is not null
                           group by 1, 2, 3, 4""")
        df = w.merge(k.rename(columns={"strike_price": "kk"}), on=["secid", "exdate"])
        df = df[(df.strike_price >= 0.95 * df.kk) & (df.strike_price <= 1.05 * df.kk)]
        df = df.groupby(["secid", "date", "exdate"], as_index=False)[["s", "n"]].sum()
        df["iv_near"] = df.s / df.n
        df[["secid", "date", "exdate", "iv_near", "n"]].to_parquet(os.path.join(OUT, f"om_near_iv_jan_{y}.parquet"), index=False)
        log(f"near_iv_jan {y} rows={len(df)}")
    log("ALL DONE")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log("ERROR " + repr(e) + " " + traceback.format_exc()[-800:])
        raise
