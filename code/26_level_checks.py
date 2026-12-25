"""Step 26 - Open interest over volume on the expiration day: next chain, winsorising, subsamples (diagnostic plan, E6)."""
import os

here = os.path.dirname(os.path.abspath(__file__))
s23 = open(os.path.join(here, "23_main_test_forms.py")).read()
s23 = s23[s23.index("C = chains()"):s23.index("u = G.drop_duplicates")]
exec(open(os.path.join(here, "diag_common.py")).read())
exec(s23)
Y = ["pin25", "pin10", "pinx", "dx"]
G["dx"] = G.pinx - G.midx
N = next_chain()
G = G.merge(N, on=["permno", "date", "k"], how="left")
G["third"] = (G.date.dt.dayofweek == 4) & G.date.dt.day.between(15, 21)
G["quarterly"] = G.third & G.date.dt.month.isin([3, 6, 9, 12])


def go(name, z, xs=("advw",), contrasts=()):
    for dep, r in est_many(z, Y, list(xs)).items():
        note(f"{name}_{dep}", r, scale=100, contrasts=contrasts)
    json.dump(OUTD, open(OUT + "diag_level_checks.json", "w"), indent=1, default=float)


f = G[G.date.dt.dayofweek == 4]
f = f[f.groupby("g").oi_next.transform("count") > 0].copy()
f["advn"] = f.oi_next.fillna(0) * 100 / f.shvol20 * 100
f["advn"] = f.advn.clip(upper=f.advn.quantile(0.99))
OUTD["corr_expiring_next"] = float(f[["advw", "advn"]].corr().iloc[0, 1])
print("corr", OUTD["corr_expiring_next"], flush=True)
for sub, z in (("all", f), ("third", f[f.third]), ("other", f[~f.third])):
    go(f"next_{sub}", z, ("advw", "advn"), [("advw", "advn")])
for q in (0.95, 0.999):
    go(f"wins{q}", G.assign(advw=G.adv.clip(upper=G.adv.quantile(q))))
go("no_quarterly", G[~G.quarterly])
u = G.drop_duplicates("g")
go("no_top_decile", G[G.near <= u.near.quantile(0.9)])
med = u.groupby("date").adv20.median().rename("med").reset_index()
G = G.merge(med, on="date")
go("liquid", G[G.adv20 > G.med])
go("illiquid", G[G.adv20 <= G.med])
print("DONE", flush=True)
