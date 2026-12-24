"""Step 24 - Open interest by strike of the expiring chain on each of the four sessions before E (diagnostic plan, E1).

The report of session E-j holds the open interest at the close of E-j-1.
Output: ~/essay_data/raw/om_oi_days_YYYY.parquet (secid, exdate, j, k, oi)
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
    exp = pd.to_datetime(pd.read_parquet(OUT + f"om_expiries_{y}.parquet").exdate.unique())
    out = []
    for j in (1, 2, 3, 4):
        cal = pd.DataFrame({"e": days, "q": days.shift(j)}).dropna()
        cal = cal[(cal.e.dt.year == y) & (cal.q.dt.year == y) & cal.e.isin(exp)]
        vals = ",".join(f"(DATE '{r.e:%Y-%m-%d}', DATE '{r.q:%Y-%m-%d}')" for r in cal.itertuples())
        df = db.raw_sql(f"""with c(e, q) as (values {vals})
            select o.secid, o.exdate, o.strike_price/1000.0 as k, sum(o.open_interest) oi
            from optionm.opprcd{y} o join c on o.exdate = c.e and o.date = c.q group by 1,2,3""")
        df["j"] = j
        for c in ("secid", "k", "oi"):
            df[c] = df[c].astype("float32" if c == "oi" else "float64")
        out.append(df)
    df = pd.concat(out)
    df.to_parquet(OUT + f"om_oi_days_{y}.parquet", index=False)
    print(time.strftime("%H:%M:%S"), y, len(df), flush=True)
print("DONE", flush=True)
