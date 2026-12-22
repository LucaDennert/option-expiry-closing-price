"""Step 15 - Pinning by liquidity tercile (plan: results/revision_plan.md, addendum).

The sample code of 08_robustness.py is executed here, so that the sample and the variables are identical.
Output: ~/essay_data/results/table11_liquidity_split.json
"""
import os

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "08_robustness.py")).read()
head = src[:src.index("# distance-bin x volatility dummies as regressors")]
exec(compile(head.replace('"table6_robustness.json"', '"table11_tmp.json"'), "08_head", "exec"))
dv = pd.get_dummies(S.dv, prefix="dv", drop_first=True, dtype=float)
S = pd.concat([S, dv], axis=1)
DV = list(dv.columns)
for b in [25, 10]:
    S[f"mid{b}"] = ((S.mid_q - S.kstar).abs() / S.kstar * 1e4 <= b).astype(float)
S["liq"] = S.groupby("date").adv20.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False)).astype(int)
Z = ["expx", "oir", "exp_oir"]
out = {}


def keep(name, r, cols):
    out[name] = {"nobs": int(r.nobs), "params": {k: float(r.params[k]) for k in cols},
                 "se": {k: float(r.std_errors[k]) for k in cols}, "t": {k: float(r.tstats[k]) for k in cols}}
    json.dump(out, open(OUT + "table11_liquidity_split.json", "w"), indent=1, default=float)


for g in range(3):
    s = S[S.liq == g]
    out[f"group{g}"] = {"treated": int(s.is_exp.sum()), "placebo": int((~s.is_exp).sum()), "stocks": int(s.permno.nunique()),
                        "adv_median_musd": float(s.adv20.median() / 1e6), "mcap_median_bn": float(s.dlycap.median() / 1e6),
                        "half_spread_median_bp": float(s.hs_bp.median()),
                        "oir_treated": float(s[s.is_exp].oir.mean()), "oir_placebo": float(s[~s.is_exp].oir.mean()),
                        "pin25_placebo": float(s[~s.is_exp].pin25.mean())}
    for dep in ["pin25", "mid25", "pin10", "mid10"]:
        keep(f"g{g}_{dep}", run(res, f"g{g}_{dep}", dep, Z + DV, s), Z)
X = list(Z)
for g in [1, 2]:
    S[f"L{g}"] = (S.liq == g).astype(float)
    X.append(f"L{g}")
    for z in Z:
        S[f"{z}_L{g}"] = S[z] * S[f"L{g}"]
        X.append(f"{z}_L{g}")
for dep in ["pin25", "mid25", "pin10", "mid10"]:
    keep(f"pooled_{dep}", run(res, f"pooled_{dep}", dep, X + DV, S), X)
print("DONE", json.dumps({k: v for k, v in out.items() if k.startswith("group")}), flush=True)
