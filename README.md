# Should Options Settle at the Close? Expiration hedging and the design of the closing auction

Essay for **21048 Market Structure and Information-Based Models** (Università Bocconi, a.y. 2026–2027).
Author: Luca Dennert.

US equity options settle on the closing-auction price. The essay asks whether that is a sound design: a
Kyle-style batch-auction model shows that what matters is dealers' gamma relative to auction depth and its sign;
the empirical part tests the model's predictions on CRSP and OptionMetrics (2016 - Aug 2025) and measures the sign
of dealer positions with Cboe Open-Close signed volume (C1, Jul-Dec 2022).

**Main results**

- Closes cluster at the max-open-interest strike. With controls for the starting distance to the strike
  (10-bp bins x volatility terciles), the open-interest gradient of the probability of closing within 0.25%
  of the strike is 3.6 pp steeper on expiration days than for a placebo strike that does not expire
  (t = 6.1); the placebo gradient itself is negative.
- Where open interest at the strike was built in the week before expiration while implied volatility rose
  (a proxy for end-user buying, i.e. dealers short gamma), the gradient turns negative (-7.0 pp relative to
  expirations without new open interest, t = -3.8).
- Signed volume from the Cboe Open-Close Volume Summary (C1, July-December 2022) does not confirm that proxy:
  customers were net opening buyers at the strike in 48% of the expirations it classifies as end-user buying
  and in 52% of those it classifies as selling. Market makers were net long at the strike in 58% of
  expirations. Six months are too few for the pinning test itself.
- A proxy chosen on the Cboe data by a rule fixed in advance (`results/calibration_plan.md`), open interest built
  in the last week, passes the 55% balanced-accuracy threshold narrowly (55.1%); tested once on 2016-2025 excluding
  Jul-Dec 2022, the pinning gradient is 2.1 pp lower where it signals customer buying (t = -2.0; -1.9 pp, t = -2.5
  for the 0.10% band).
- Among optionable stocks, high expiring gamma makes the closing move 0.4-0.9 bp smaller. Having options
  expire has no effect on its own once size and liquidity are controlled for.
- Closing moves reverse overnight by 43-58% on all types of day, with no extra reversal on expiration days.
- The test of the 2022 Tuesday/Thursday SPX expirations is matched by its placebo and is uninformative.

The paper is in [`paper/main.pdf`](paper/main.pdf).

## Repository structure

```
code/
  01_extract.py            raw data from WRDS (CRSP v2 daily, OptionMetrics IvyDB US, link tables)
  02_build_expiries.py     open interest by strike, Black-Scholes gamma, max-OI strike per expiration
  03_build_panel.py        stock-day panel: closing-move proxy, overnight return, gamma intensity
  04_checks.py             data checks (Appendix B)
  05_analysis.py           first-pass results (Tables 1, 4, 9, 10) and data for Figure 1
  06_proxy_validation.py   CRSP closing quotes vs TAQ, 13 Feb 2009 (Appendix A)
  07_figure.py             Figure 1
  08_robustness.py         pinning with starting-distance controls and OI-based placebo gradient (Table 2),
                           size/liquidity checks (Table 3), total reversal slopes with CIs
  08b_liquidity.py         Table 3, columns with date x liquidity-decile effects among optionable stocks
  09_extract_demand.py     open interest and implied volatility at K* in the 10 days before expiration;
                           share of expiring open interest in adjusted contracts
  10_demand_tests.py       demand-proxy test (Table 5), adjusted-contract and index-event exclusions
  11a_export_keys.py       expiring stock-days of Jul-Dec 2022 with their max-OI strikes (for the Cboe check)
  11_cboe_openclose.py     local processing of the Cboe Open-Close Volume Summary (C1, 1-minute files):
                           market makers' net position and customers' opening flow at K*
  11b_cboe_tests.py        Cboe check of the demand proxy and of pinning by dealer position (Table 6)
  12a_extract_near_iv.py   implied volatility of the expiring strikes within 5% of K* (calibration candidate d)
  12_proxy_calibration.py  calibration of the dealer-position proxy on Cboe signed volume and out-of-sample test
                           (Table 7; plan fixed in advance in results/calibration_plan.md)
results/                   estimation output (aggregate statistics only)
paper/                     LaTeX source, bibliography, figure and compiled PDF
```

## Replication

1. Run `code/01_extract.py` to `code/05_analysis.py`, then `08_robustness.py`, `08b_liquidity.py`, `09_extract_demand.py`, `10_demand_tests.py` and `11a_export_keys.py`, on the WRDS cloud (they read and write `~/essay_data/`).
   For Tables 6-7, download the Cboe Open-Close Volume Summary (C1, 1-minute, Jul-Dec 2022) from Cboe DataShop,
   run `11_cboe_openclose.py` locally with the keys from step 11a, copy `codes.txt` to `~/essay_data/cboe/`
   and run `11b_cboe_tests.py`, `12a_extract_near_iv.py` and `12_proxy_calibration.py` on WRDS.
   Step 1 takes about one hour; the rest a few minutes.
2. Copy `~/essay_data/results/*` into `results/`, then run `python code/07_figure.py`.
3. Compile the paper: `cd paper && latexmk -pdf main.tex`.

Requirements: Python 3 with `pandas`, `numpy`, `pyarrow`, `linearmodels`, `matplotlib`, `wrds`; a WRDS account
with access to CRSP and OptionMetrics.

## Data

CRSP, OptionMetrics and TAQ data are licensed through WRDS, and the Cboe Open-Close data through Cboe
DataShop; none of them is included in this repository.
Only code and aggregate results are shared.
