"""Step 22 - The signed order that equation (3) sends to the auction, and its reversal (diagnostic plan, B)."""
import os

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "diag_common.py")).read())
C = chains()
C["oi"] = C.oi_c + C.oi_p
N = next_chain()
B = F[F.optionable & F.vol20.notna() & F.shvol20.gt(0) & F.on_bp.notna()][
    ["permno", "date", "is_exp", "prc", "mid_q", "vol20", "shvol20", "hs_bp"]].copy()
y = pd.concat([pd.read_parquet(P + f"panel_{q}.parquet", columns=["permno", "date", "auc_proxy", "r_on"]) for q in range(2016, 2026)])
B = B.merge(y, on=["permno", "date"])
B["move"], B["night"] = wins(B.auc_proxy * 1e4, 0.005), wins(B.r_on * 1e4, 0.005)
B["s"] = (B.vol20 * np.sqrt(10 / 390)).clip(lower=0.0005)
B["third"] = (B.date.dt.dayofweek == 4) & B.date.dt.day.between(15, 21)


def order(ch, col, eq=False):
    """order left to a dealer long `col` contracts at each strike, percent of average daily volume (positive = buy)"""
    z = ch.merge(B[["permno", "date", "mid_q", "s", "shvol20"]], on=["permno", "date"])
    z = z[(z.k / z.mid_q - 1).abs() <= 0.05].copy()
    if eq:
        z["q"] = z.groupby(["permno", "date"])[col].transform("mean")
    else:
        z["q"] = z[col]
    above = np.where(np.isclose(z.mid_q, z.k), 0.5, (z.mid_q > z.k).astype(float))
    z["h"] = -z.q * 100 * (above - ndtr(np.log(z.mid_q / z.k) / z.s)) / z.shvol20 * 100
    return z.groupby(["permno", "date"], as_index=False).h.sum()


Cx = C.rename(columns={"E": "date"})
for nm, ch, col, eq in [("H", Cx, "oi", False), ("H_eq", Cx, "oi", True), ("H_call", Cx, "oi_c", False), ("H_put", Cx, "oi_p", False),
                        ("H_next", N, "oi_next", False), ("H_next_eq", N, "oi_next", True)]:
    B = B.merge(order(ch, col, eq).rename(columns={"h": nm}), on=["permno", "date"], how="left")
for c in ["H", "H_eq", "H_call", "H_put", "H_next", "H_next_eq"]:
    v = B[c].dropna()
    OUTD["dist_" + c] = {"n": int(len(v)), "sd": float(v.std()), **{f"p{p}": float(v.quantile(p / 100)) for p in (1, 5, 25, 50, 75, 95, 99)}}
    B[c] = B[c].clip(v.quantile(0.005), v.quantile(0.995))
print(json.dumps(OUTD), flush=True)
X = B[B.is_exp & B.H.notna()].copy()
fri = X[(X.date.dt.dayofweek == 4)].copy()
fri["H_next"], fri["H_next_eq"] = fri.H_next.fillna(0), fri.H_next_eq.fillna(0)
Y = B[~B.is_exp & (B.date.dt.dayofweek == 4) & B.H_next.notna()].copy()
for dep in ["move", "night"]:
    note(f"{dep}_H", ols(X, dep, ["H"]))
    note(f"{dep}_H_eq", ols(X, dep, ["H", "H_eq"]), contrasts=[("H", "H_eq")])
    note(f"{dep}_H_next", ols(fri, dep, ["H", "H_next"]), contrasts=[("H", "H_next")])
    note(f"{dep}_full", ols(fri, dep, ["H", "H_eq", "H_next", "H_next_eq"]), contrasts=[("H", "H_next")])
    note(f"{dep}_full_third", ols(fri[fri.third], dep, ["H", "H_eq", "H_next", "H_next_eq"]), contrasts=[("H", "H_next")])
    note(f"{dep}_full_other", ols(fri[~fri.third], dep, ["H", "H_eq", "H_next", "H_next_eq"]), contrasts=[("H", "H_next")])
    note(f"{dep}_callput", ols(X, dep, ["H_call", "H_put", "H_eq"]), contrasts=[("H_call", "H_put")])
    note(f"{dep}_nonexpiring", ols(Y, dep, ["H_next", "H_next_eq"]))
    json.dump(OUTD, open(OUT + "diag_signed_auction.json", "w"), indent=1, default=float)
# ratio: share of the predicted move that is reversed is read from the two coefficients; closing move conditional on the night
note("night_on_move_and_H", ols(X, "night", ["move", "H", "H_eq"]))
json.dump(OUTD, open(OUT + "diag_signed_auction.json", "w"), indent=1, default=float)
print("DONE", flush=True)
