"""Step 6 - Validate the closing-quote proxy (Appendix A.1).

Compares CRSP closing bid/ask with TAQ quotes on 13 February 2009, the only day of millisecond TAQ
available in the WRDS sample libraries (taqmsamp). time_m is seconds after midnight; 57600 = 16:00.
Output: ~/essay_data/results/table12_taq.json (Table 11 of the paper)
"""
import json
import os

import pandas as pd
import wrds

db = wrds.Connection(wrds_username=os.environ.get("WRDS_USERNAME"))

pre = db.raw_sql("""select distinct on (sym_root) sym_root, best_bid, best_ask from taqmsamp.nbbom_20090213
                    where sym_suffix is null and time_m < 57600 and best_bid > 0 and best_ask > 0
                    order by sym_root, time_m desc, qu_seqnum desc""")
post = db.raw_sql("""select distinct on (sym_root) sym_root, best_bid, best_ask from taqmsamp.nbbom_20090213
                     where sym_suffix is null and time_m between 57600 and 59400 and best_bid > 0 and best_ask > 0
                     order by sym_root, time_m desc, qu_seqnum desc""")
nyse = db.raw_sql("""select distinct on (sym_root) sym_root, bid, ask from taqmsamp.cqm_20090213
                     where sym_suffix is null and ex = 'N' and time_m < 57600 and bid > 0 and ask > 0
                     order by sym_root, time_m desc, qu_seqnum desc""")
first = db.raw_sql("""select distinct on (sym_root) sym_root, best_bid bid_first, best_ask ask_first
                      from taqmsamp.nbbom_20090213
                      where sym_suffix is null and time_m between 57600 and 59400 and best_bid > 0 and best_ask > 0
                      order by sym_root, time_m, qu_seqnum""")
cr = db.raw_sql("""select ticker, dlybid, dlyask, primaryexch from crsp.dsf_v2
                   where dlycaldt = '2009-02-13' and sharetype = 'NS' and securitytype = 'EQTY'""")

m = cr.merge(pre, left_on="ticker", right_on="sym_root").merge(post, on="sym_root", suffixes=("_pre", "_post")).merge(first, on="sym_root")
m = m[(m.dlybid > 0) & (m.dlyask > 0)].copy()
eq = lambda a, b, c, d: (abs(a - b) < 1e-6) & (abs(c - d) < 1e-6)
m["nbbo_pre"] = eq(m.dlybid, m.best_bid_pre, m.dlyask, m.best_ask_pre)
m["nbbo_post"] = eq(m.dlybid, m.best_bid_post, m.dlyask, m.best_ask_post)
m["nbbo_first_post"] = eq(m.dlybid, m.bid_first, m.dlyask, m.ask_first)
print(m.groupby("primaryexch")[["nbbo_pre", "nbbo_first_post", "nbbo_post"]].agg(["mean", "count"]).round(3))

# The two quotes around 16:00 are often identical. Where they differ, which one does CRSP report?
d = m[(m.best_bid_pre != m.bid_first) | (m.best_ask_pre != m.ask_first)]
print("quotes differ:", d.groupby("primaryexch")[["nbbo_pre", "nbbo_first_post"]].agg(["mean", "count"]).round(3), sep="\n")

n = cr[cr.primaryexch == "N"].merge(nyse, left_on="ticker", right_on="sym_root")
n = n[n.dlybid > 0]
print("NYSE: equal to last NYSE quote before 16:00:", eq(n.dlybid, n.bid, n.dlyask, n.ask).mean().round(3), len(n))

q = ["nbbo_pre", "nbbo_first_post", "nbbo_post"]
out = {"all": {e: {"n": int(len(g)), **{c: float(g[c].mean()) for c in q}} for e, g in m.groupby("primaryexch")},
       "quotes_differ": {e: {"n": int(len(g)), **{c: float(g[c].mean()) for c in q[:2]}} for e, g in d.groupby("primaryexch")},
       "nyse_last_primary_quote": {"n": int(len(n)), "share": float(eq(n.dlybid, n.bid, n.dlyask, n.ask).mean())}}
json.dump(out, open(os.path.expanduser("~/essay_data/results/table12_taq.json"), "w"), indent=1)
