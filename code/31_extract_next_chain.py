"""Step 31 - The next expiration on every Friday, strikes without open interest included (diagnostic plan, H3).

01_extract.py kept only strikes with positive open interest, so a strike that was quoted with none could not be told from one that was
not quoted. Same definition of the next expiration (the first within 35 days that has open interest).
Output: ~/essay_data/raw/om_next_all_YYYY.parquet (secid, date, k, oi)
"""
import os
import time

import wrds

OUT = os.path.expanduser("~/essay_data/raw/")
db = wrds.Connection(wrds_username=os.environ.get("WRDS_USERNAME"))
for y in range(2016, 2026):
    df = db.raw_sql(f"""with x as (select secid, date, exdate, strike_price/1000.0 k, open_interest oi,
                                min(case when open_interest > 0 then exdate end) over (partition by secid, date) mn
                         from optionm.opprcd{y} where extract(isodow from date)=5 and exdate - date between 1 and 35)
              select secid, date, k, sum(oi) oi from x where exdate = mn group by 1,2,3""")
    df["oi"] = df.oi.astype("float32")
    df.to_parquet(OUT + f"om_next_all_{y}.parquet", index=False)
    print(time.strftime("%H:%M:%S"), y, len(df), round(float((df.oi == 0).mean()), 3), flush=True)
print("DONE", flush=True)
