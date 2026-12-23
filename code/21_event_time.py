"""Step 21 - The strikes of the expiring chain on the days around the expiration (diagnostic plan, A)."""
import os

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "diag_common.py")).read())
C = chains()
C["l6"] = np.log1p(C.oi_c6 + C.oi_p6)
C["l1"] = np.log1p(C.oi_c + C.oi_p)
fac = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "fac"]) for y in range(2016, 2026)])
B = D[D.optionable & D.vol20.notna() & ~D.date.isin(EARLY)][["permno", "date", "prc", "mid_q", "prc_prev", "vol20", "is_exp"]].copy()
B = B.rename(columns={"prc_prev": "prev_close"}).merge(fac, on=["permno", "date"], how="left")
B["vt"] = B.groupby("date").vol20.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
fE = fac.rename(columns={"date": "E", "fac": "facE"})
C = C.merge(fE, on=["permno", "E"])
C["iE"] = SESS.reindex(C.E).values
third = (C.E.dt.dayofweek == 4) & C.E.dt.day.between(15, 21)
weekly = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "is_exp", "ei"]) for y in range(2016, 2026)])
ei = weekly[weekly.is_exp][["permno", "date", "ei"]].rename(columns={"date": "E"})
C = C.merge(ei, on=["permno", "E"], how="left")
C["third"] = (C.E.dt.dayofweek == 4) & C.E.dt.day.between(15, 21)
RES = {}
for ver, x, ds in [("oi_E6", "l6", range(-4, 5)), ("oi_E1", "l1", range(0, 5))]:
    for d_ in ds:
        c = C[C[x].notna()].copy()
        c["i"] = c.iE + d_
        c = c[c.i < len(SESS_D)]
        c["date"] = SESS_D[c.i.values.astype(int)]
        c = c.merge(B, on=["permno", "date"])
        c = c[np.isclose(c.fac, c.facE)]
        c = c[c.is_exp] if d_ == 0 else c[~c.is_exp]
        c["g"] = c.permno.astype(str) + "_" + c.E.dt.strftime("%Y%m%d")
        c = grid2(c)
        for sub, m in [("all", None), ("third", c.third), ("other", ~c.third)]:
            z = c if m is None else c[m]
            for dep in (["pin25", "pin10"] if sub == "all" else ["pin25"]):
                r = est(z, dep, [x])
                RES[ver, sub, dep, d_] = r
                note(f"{ver}_{sub}_{dep}_d{d_:+d}", r, scale=100 * L10)
    for sub, dep in [("all", "pin25"), ("all", "pin10"), ("third", "pin25"), ("other", "pin25")]:
        z0 = RES[ver, sub, dep, 0]
        s = 100 * L10
        sets = {"after": [1, 2, 3, 4]} | ({"before": [-4, -3, -2, -1]} if ver == "oi_E6" else {})
        for lab, q in sets.items():
            OUTD[f"{ver}_{sub}_{dep}_mean_{lab}"] = combo([(RES[ver, sub, dep, j], x, s / 4) for j in q])
            OUTD[f"{ver}_{sub}_{dep}_day0_minus_{lab}"] = combo([(z0, x, s)] + [(RES[ver, sub, dep, j], x, -s / 4) for j in q])
            print(ver, sub, dep, lab, OUTD[f"{ver}_{sub}_{dep}_mean_{lab}"], OUTD[f"{ver}_{sub}_{dep}_day0_minus_{lab}"], flush=True)
    json.dump(OUTD, open(OUT + "diag_event_time.json", "w"), indent=1, default=float)
print("DONE", flush=True)
