"""Step 20 - Open interest by strike six sessions before each expiration (diagnostic plan, A).

The report of session E-5 holds the open interest at the close of E-6. Same query as 01, one date per expiration.
Output: ~/essay_data/raw/om_oi_before_YYYY.parquet
"""
import os
import time

import pandas as pd
import wrds

OUT = os.path.expanduser("~/essay_data/raw/")
db = wrds.Connection(wrds_username=os.environ.get("WRDS_USERNAME"))
for y in range(2016, 2026):
    days = pd.concat([pd.read_parquet(OUT + f"crsp_dsf_{yy}.parquet", columns=["date"]) for yy in (y - 1, y)]).date
    days = pd.Series(pd.to_datetime(days.drop_duplicates())).sort_values().reset_index(drop=True)
    cal = pd.DataFrame({"e": days, "q": days.shift(5)}).dropna()
    exp = pd.to_datetime(pd.read_parquet(OUT + f"om_expiries_{y}.parquet").exdate.unique())
    cal = cal[(cal.e.dt.year == y) & (cal.q.dt.year == y) & cal.e.isin(exp)]
    vals = ",".join(f"(DATE '{r.e:%Y-%m-%d}', DATE '{r.q:%Y-%m-%d}')" for r in cal.itertuples())
    df = db.raw_sql(f"""with c(e, q) as (values {vals})
        select o.secid, o.exdate, o.strike_price/1000.0 as k,
               sum(case when o.cp_flag='C' then o.open_interest else 0 end) oi_c6,
               sum(case when o.cp_flag='P' then o.open_interest else 0 end) oi_p6
        from optionm.opprcd{y} o join c on o.exdate = c.e and o.date = c.q group by 1,2,3""")
    df.to_parquet(OUT + f"om_oi_before_{y}.parquet", index=False)
    print(time.strftime("%H:%M:%S"), y, len(df), flush=True)
print("DONE", flush=True)
