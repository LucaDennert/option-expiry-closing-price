"""Step 27 - Main test with open interest over volume: remaining rows of the tables, and compact export (results/diagnostic_plan.md).

Strikes at least 0.60% apart, deciles of past and implied volatility, strikes inside and outside the band at the previous close,
closing midpoint, distribution of the final distance. Then the estimates by day of 25_fresh_oi.py in one CSV file.
Output: ~/essay_data/results/table17_volume.json, table18_event_time.csv
"""
import os

here = os.path.dirname(os.path.abspath(__file__))
s23 = open(os.path.join(here, "23_main_test_forms.py")).read()
s23 = s23[s23.index("C = chains()"):s23.index("u = G.drop_duplicates")]
exec(open(os.path.join(here, "diag_common.py")).read())
exec(s23)


def go(name, z, deps, xs=("advw",), contrasts=()):
    for dep, r in est_many(z, deps, list(xs)).items():
        note(f"{name}_{dep}", r, scale=100, contrasts=contrasts)
    json.dump(OUTD, open(OUT + "table17_volume.json", "w"), indent=1, default=float)


G["dx"], G["d25"], G["d10"] = G.pinx - G.midx, G.pin25 - G.mid25, G.pin10 - G.mid10
a1 = (G.prc - G.k).abs() / G.k * 1e4
EDGES = [0, 10, 25, 50, 100, 200, np.inf]
BANDS = []
for lo, hi in zip(EDGES[:-1], EDGES[1:]):
    b = f"d_{lo}_{hi}"
    G[b] = ((a1 <= hi) & ((a1 > lo) if lo else True)).astype(float)
    BANDS.append(b)
go("all", G, ["pin25", "pin10", "pinx", "mid25", "mid10", "midx", "d25", "d10", "dx"])
go("dist", G, BANDS)
G["adv_in"], G["adv_out"] = G.advw * (G.dist.abs() <= 25), G.advw * (G.dist.abs() > 25)
go("start", G, ["pin25", "pin10", "pinx", "dx"], ("adv_in", "adv_out"), [("adv_in", "adv_out")])
z = G.sort_values(["g", "k"])
z["gap"] = z.groupby("g").k.diff() / z.k
near = z.groupby("g").gap.transform("min")
go("apart60", z[near >= 0.006], ["pin25", "pin10", "pinx", "dx"])
iv = F.loc[F.is_exp, ["permno", "date", "sig_atm"]].dropna()
v = F[F.optionable & F.vol20.notna()][["permno", "date", "vol20"]].copy()
v["vd"] = v.groupby("date").vol20.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
G = G.merge(v[["permno", "date", "vd"]], on=["permno", "date"]).merge(iv, on=["permno", "date"], how="left")
q = G[G.sig_atm.notna()].drop_duplicates("g")[["g", "sig_atm"]].copy()
q["ivd"] = pd.qcut(q.sig_atm.rank(method="first"), 10, labels=False)
G = G.merge(q[["g", "ivd"]], on="g", how="left")
b0 = G.cell.str.split("_").str[0]
for lab, c in (("vol", "vd"), ("iv", "ivd")):
    z = G[G[c].notna()].copy()
    z["cell"] = b0[z.index] + "_" + z[c].astype(int).astype(str)
    go("deciles_" + lab, z, ["pin25", "pin10", "pinx", "dx"])

J = json.load(open(OUT + "diag_fresh_oi.json"))
rows = ["measure,sample,outcome," + ",".join(f"{a}{d:+d}" for d in range(-4, 5) for a in ("b", "se")) + ",m,sem,net,senet,netb,senetb,neta,seneta"]
for m, os_ in (("lev", ["pin25", "pin10", "pinx", "midx", "dx"]), ("log", ["pin25", "pin10", "pinx", "midx", "dx"]),
               ("levpath", ["pin25"]), ("logpath", ["pin25"])):
    for s in ("all", "third", "other"):
        for o in os_:
            c = [J[f"{m}_{s}_{o}_d{d:+d}"]["lev" if m[:3] == "lev" else "x"] for d in range(-4, 5)]
            c += [J[f"{m}_{s}_{o}_{w_}"] for w_ in ("mean_around", "day0_minus_around", "day0_minus_before", "day0_minus_after")]
            rows.append(f"{m},{s},{o}," + ",".join(f"{x['est']:.4f},{x['se']:.4f}" for x in c))
open(OUT + "table18_event_time.csv", "w").write("\n".join(rows) + "\n")
print("DONE", flush=True)
