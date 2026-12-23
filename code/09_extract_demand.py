"""Step 9 - Extra OptionMetrics extraction for the demand-pressure test and the adjusted-contract check.

For every underlying and expiration date, on the max-OI strike K* of the expiring contracts:
  * open interest and implied volatility on each of the 10 calendar days before expiration,
    so that the change in OI and IV over the last week can be measured;
For every underlying and expiration date, on all expiring contracts:
  * the share of expiring open interest in non-standard (adjusted) contracts (ss_flag <> '0'),
    and whether the K* contracts themselves are adjusted.
K* is recomputed in SQL as the strike with the largest call+put open interest reported on the expiration date
(i.e. at the previous close), the same definition as in 02_build_expiries.py.
Output: ~/essay_data/raw/om_kstar_path_YYYY.parquet, om_kstar_path_jan_YYYY.parquet, om_adjusted_YYYY.parquet
"""
import os
import sys
import time
import traceback

import wrds

OUT = os.path.expanduser("~/essay_data/raw")
LOG = os.path.expanduser("~/essay_data/extract09.log")
WRDS_USER = os.environ.get("WRDS_USERNAME")
YEARS_OM = range(2016, 2026)
JAN_ONLY = "--january" in sys.argv  # only the December sessions of January expirations


def log(msg):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S") + " " + msg + "\n")


def main():
    db = wrds.Connection(wrds_username=WRDS_USER)
    for y in YEARS_OM:
        kstar = f"""with e as (select secid, exdate, strike_price, sum(open_interest) oi
                               from optionm.opprcd{y}
                               where date = exdate and open_interest > 0
                               group by 1, 2, 3),
                         k as (select distinct on (secid, exdate) secid, exdate, strike_price
                               from e order by secid, exdate, oi desc, strike_price)"""
        if not JAN_ONLY:
            q1 = f"""{kstar}
                     select o.secid, o.date, o.exdate, o.strike_price/1000.0 as k, o.cp_flag,
                            sum(o.open_interest) oi, avg(o.impl_volatility) iv, max(o.ss_flag) ss
                     from optionm.opprcd{y} o join k
                       on o.secid = k.secid and o.exdate = k.exdate and o.strike_price = k.strike_price
                     where o.exdate - o.date between 0 and 10
                     group by 1, 2, 3, 4, 5"""
            df = db.raw_sql(q1)
            df.to_parquet(os.path.join(OUT, f"om_kstar_path_{y}.parquet"), index=False)
            log(f"kstar_path {y} rows={len(df)}")

        # expirations in the first days of January: the sessions of late December are in the previous year's table
        # (two queries on the date index and a join here: much faster than a join in SQL)
        jan = f"and date <= DATE '{y}-01-12'"
        k = db.raw_sql(kstar.replace("where date = exdate", "where date = exdate " + jan) + " select * from k")
        w = db.raw_sql(f"""select secid, date, exdate, strike_price, cp_flag,
                                  sum(open_interest) oi, avg(impl_volatility) iv, max(ss_flag) ss
                           from optionm.opprcd{y - 1}
                           where date >= DATE '{y - 1}-12-20' and exdate between DATE '{y}-01-01' and DATE '{y}-01-12'
                             and exdate - date <= 10
                           group by 1, 2, 3, 4, 5""")
        df = w.merge(k, on=["secid", "exdate", "strike_price"])
        df["k"] = df.strike_price / 1000.0
        df = df[["secid", "date", "exdate", "k", "cp_flag", "oi", "iv", "ss"]]
        df.to_parquet(os.path.join(OUT, f"om_kstar_path_jan_{y}.parquet"), index=False)
        log(f"kstar_path_jan {y} rows={len(df)}")
        if JAN_ONLY:
            continue

        q2 = f"""select secid, exdate,
                        sum(open_interest) oi_all,
                        sum(case when ss_flag <> '0' then open_interest else 0 end) oi_adj
                 from optionm.opprcd{y}
                 where date = exdate and open_interest > 0
                 group by 1, 2"""
        df = db.raw_sql(q2)
        df.to_parquet(os.path.join(OUT, f"om_adjusted_{y}.parquet"), index=False)
        log(f"adjusted {y} rows={len(df)}")
    log("ALL DONE")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log("ERROR " + repr(e) + " " + traceback.format_exc()[-800:])
        raise
