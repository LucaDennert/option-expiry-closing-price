"""Step 23 - Other forms of the main test (diagnostic plan, C)."""
import os

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "diag_common.py")).read())
C = chains()
C["oi"] = C.oi_c + C.oi_p
C = C.rename(columns={"E": "date"})
ex = pd.concat([pd.read_parquet(P + f"panel_{y}.parquet", columns=["permno", "date", "primaryexch"]) for y in range(2016, 2026)])
B = F[F.optionable & F.is_exp & F.vol20.notna() & F.shvol20.gt(0)][
    ["permno", "date", "prc", "mid_q", "prev_close", "vol20", "shvol20", "adv20"]].merge(ex, on=["permno", "date"])
allv = F[F.optionable & F.vol20.notna()][["permno", "date", "vol20"]].copy()
allv["vt"] = allv.groupby("date").vol20.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
B = B.merge(allv[["permno", "date", "vt"]], on=["permno", "date"])
Z = C.merge(B, on=["permno", "date"])
Z["g"] = Z.permno.astype(str) + "_" + Z.date.dt.strftime("%Y%m%d")
G = grid2(Z.copy())
S1 = 100 * L10
save = lambda: json.dump(OUTD, open(OUT + "diag_main_forms.json", "w"), indent=1, default=float)  # noqa: E731


def prep(G):
    G["loi"], G["lc"], G["lp"] = np.log1p(G.oi), np.log1p(G.oi_c), np.log1p(G.oi_p)
    G["adv"] = G.oi * 100 / G.shvol20 * 100  # percent of average daily volume
    u = G.groupby(["g", "date"], as_index=False).adv.sum()
    u["dose"] = u.groupby("date").adv.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
    G = G.merge(u[["g", "dose", "adv"]].rename(columns={"adv": "near"}), on="g")
    G["advw"] = G.adv.clip(upper=G.adv.quantile(0.99))
    for c in ("oi_c", "oi_p"):
        a = G[c] * 100 / G.shvol20 * 100
        G["w" + c[-1]] = a.clip(upper=a.quantile(0.99))
    for j in range(3):
        G[f"loi_d{j}"], G[f"adv_d{j}"] = G.loi * (G.dose == j), G.advw * (G.dose == j)
    return G


G = prep(G)
u = G.drop_duplicates("g")
OUTD["intensity"] = {"strike_adv_pct": {f"p{p}": float(G.adv.quantile(p / 100)) for p in (10, 25, 50, 75, 90, 95, 99)},
                     "near_adv_pct": {f"p{p}": float(u.near.quantile(p / 100)) for p in (10, 25, 50, 75, 90, 95, 99)},
                     "near_by_dose": u.groupby("dose").near.median().to_dict(),
                     "oi_contracts": {f"p{p}": float(G.oi.quantile(p / 100)) for p in (10, 25, 50, 75, 90)}}
v = G[(G.oi > 0) & (G.dist.abs() <= 100)]
OUTD["volume_over_oi"] = {"median": float((v.vol / v.oi).median()), "aggregate": float(v.vol.sum() / v.oi.sum()),
                          "share_above_1": float((v.vol > v.oi).mean()), "p25": float((v.vol / v.oi).quantile(.25)),
                          "p75": float((v.vol / v.oi).quantile(.75))}
print(json.dumps(OUTD), flush=True)
for dep in ["pin25", "pin10"]:
    note(f"base_{dep}", est(G, dep, ["loi"]), scale=S1)
    note(f"dose_log_{dep}", est(G, dep, ["loi_d0", "loi_d1", "loi_d2"]), scale=S1, contrasts=[("loi_d2", "loi_d0")])
    note(f"level_{dep}", est(G, dep, ["advw"]), scale=100)
    note(f"dose_level_{dep}", est(G, dep, ["adv_d0", "adv_d1", "adv_d2"]), scale=100)
    G["log10"] = G.loi / L10  # coefficient = effect of ten times more
    note(f"both_{dep}", est(G, dep, ["log10", "advw"]), scale=100)
    note(f"callput_log_{dep}", est(G, dep, ["lc", "lp"]), scale=S1, contrasts=[("lc", "lp")])
    note(f"callput_level_{dep}", est(G, dep, ["wc", "wp"]), scale=100, contrasts=[("wc", "wp")])
    save()
G["dx"] = G.pinx - G.midx
for dep in ["pinx", "midx", "dx"]:
    note(f"cent_{dep}", est(G, dep, ["loi"]), scale=S1)
    note(f"cent_dose_{dep}", est(G, dep, ["loi_d0", "loi_d1", "loi_d2"]), scale=S1)
save()
for e_ in ("N", "Q"):
    G["loi_" + e_] = G.loi * (G.primaryexch == e_)
note("exchange_pin25", est(G[G.primaryexch.isin(["N", "Q"])], "pin25", ["loi_N", "loi_Q"]), scale=S1, contrasts=[("loi_N", "loi_Q")])
note("exchange_cent", est(G[G.primaryexch.isin(["N", "Q"])], "dx", ["loi_N", "loi_Q"]), scale=S1, contrasts=[("loi_N", "loi_Q")])
yr = {y: est(G[G.date.dt.year == y], "pin25", ["loi"]) for y in range(2016, 2026)}
for y, r in yr.items():
    note(f"year_{y}", r, scale=S1)
OUTD["2021_25_minus_2016_20"] = combo([(yr[y], "loi", S1 / 5 * (1 if y > 2020 else -1)) for y in yr])
print(OUTD["2021_25_minus_2016_20"], flush=True)
save()
W5 = grid2(Z.copy(), 500)
W5 = prep(W5)
note("window5_pin25", est(W5, "pin25", ["loi"]), scale=S1)
note("window5_level_pin25", est(W5, "pin25", ["advw"]), scale=100)
W5["lq"] = W5.date.map(lambda x: 0)
q = W5.drop_duplicates("g")[["g", "date", "adv20"]].copy()
q["lq"] = q.groupby("date").adv20.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
W5 = W5.drop(columns="lq").merge(q[["g", "lq"]], on="g")
for j in range(3):
    W5[f"loi_l{j}"] = W5.loi * (W5.lq == j)
note("window5_liquidity_pin25", est(W5, "pin25", ["loi_l0", "loi_l1", "loi_l2"]), scale=S1, contrasts=[("loi_l0", "loi_l2")])
note("window5_dose_pin25", est(W5, "pin25", ["loi_d0", "loi_d1", "loi_d2"]), scale=S1, contrasts=[("loi_d2", "loi_d0")])
save()
print("DONE", flush=True)
