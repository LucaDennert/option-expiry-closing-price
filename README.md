# Should Options Settle at the Close? Expiration hedging and the design of the closing auction

Essay for **21048 Market Structure and Information-Based Models** (Università Bocconi, a.y. 2026–2027).
Author: Luca Dennert.

The closing-auction price decides which expiring US equity options are exercised, and the hedging of those options sends
order flow into it. The essay asks whether this is a sound design. A reduced-form auction model based on Kyle (1985)
gives the predictions; the empirical part tests them on CRSP and OptionMetrics (2016 - Aug 2025) and checks proxies for
dealer positions against Cboe Open-Close signed volume (C1, Jul-Dec 2022).

**Main results**

- Closes cluster at the max-open-interest strike. With controls for the starting distance to the strike
  (10-bp bins x volatility terciles), the open-interest gradient of the probability of closing within 0.25%
  of the strike is 3.6 pp steeper on expiration days than for a strike that does not expire (t = 6.1). Part of this
  comes from a negative placebo gradient; on the range of open interest where the two groups overlap it is 1.9 pp
  (t = 2.6).
- It is present in all three liquidity terciles (4.7, 3.5 and 5.1 pp), with no significant difference between them.
- Most of it is visible before the auction clears: 3.2 pp at the closing midpoint; the last step adds 0.4 pp (t = 1.4).
- Among optionable stocks closing moves are about 0.3 bp smaller when options expire. Their relation with gamma
  disappears once implied volatility is controlled for.
- Among optionable stocks closing moves reverse overnight by 41% on other days and 47% on expiration days (t = -2.5).
  The difference comes mainly from the quarterly third Fridays, when index futures expire too.
- Pinning disappears where open interest was built while implied volatility rose, but signed volume does not support
  reading this as customer buying. The best of four candidate proxies reaches a balanced accuracy of 55.1% (s.e. 1.0).
  The sign of dealer positions could not be recovered from prices and open interest.
- The test of the 2022 Tuesday/Thursday SPX expirations is matched by its placebo and is uninformative.

`results/revision_plan.md` lists the corrections and checks of the December 2026 revisions; each part was written before
the estimates it describes were computed, except where it says otherwise.

The paper is in [`paper/main.pdf`](paper/main.pdf).

## Repository structure

```
code/
  01_extract.py            raw data from WRDS (CRSP v2 daily, OptionMetrics IvyDB US, link tables)
  02_build_expiries.py     open interest by strike, Black-Scholes gamma, max-OI strike per expiration
  03_build_panel.py        stock-day panel: closing-move proxy, overnight return, gamma intensity
  04_checks.py             data checks (Appendix E)
  05_analysis.py           first-pass results (Tables 1, 11, 13; Table 6, column 6) and data for Figure 1
  06_proxy_validation.py   CRSP closing quotes vs TAQ, 13 Feb 2009 (Table 10)
  07_figure.py             Figure 1
  08_robustness.py         pinning with starting-distance controls and OI-based placebo gradient (Table 2),
                           total reversal slopes with CIs
  08b_liquidity.py         closing-move size with date x liquidity-decile effects (robustness)
  09_extract_demand.py     open interest and implied volatility at K* in the 10 days before expiration;
                           share of expiring open interest in adjusted contracts
  10_demand_tests.py       demand-proxy test (Table 7), adjusted-contract and index-event exclusions
  11a_export_keys.py       expiring stock-days of Jul-Dec 2022 with their max-OI strikes (for the Cboe check)
  11_cboe_openclose.py     local processing of the Cboe Open-Close Volume Summary (C1, 1-minute files):
                           market makers' net position and customers' opening flow at K*
  11b_cboe_tests.py        Cboe check of the demand proxy and of pinning by market makers' net flow (Table 8)
  12a_extract_near_iv.py   implied volatility of the expiring strikes within 5% of K* (calibration candidate d)
  12_proxy_calibration.py  calibration of the dealer-position proxy on Cboe signed volume and pinning test
                           (Table 9; plan in results/calibration_plan.md)
  13_revision_checks.py    pinning at the closing midpoint (Table 3), average expiration effect (Table 4), implied
                           volatility (Table 5), common support of open interest
  15_liquidity_split.py    pinning by liquidity tercile (Table 12)
  16_second_revision.py    reversals on optionable stocks, expiration-day gradients, sample counts quoted in the text
  17_reversal_checks.py    reversals by liquidity and on third Fridays (Table 6, columns 1-5)
  14_compact_results.py    drops nuisance coefficients and rounds the files in results/ (run last)
results/                   estimation output (aggregate statistics only)
paper/                     LaTeX source, bibliography, figure and compiled PDF
```

## Replication

1. Run `code/01_extract.py` to `code/05_analysis.py`, then `06_proxy_validation.py`, `08_robustness.py`, `08b_liquidity.py`, `09_extract_demand.py`, `10_demand_tests.py` and `11a_export_keys.py`, on the WRDS cloud (they read and write `~/essay_data/`).
   For Tables 8-9, download the Cboe Open-Close Volume Summary (C1, 1-minute, Jul-Dec 2022) from Cboe DataShop,
   run `11_cboe_openclose.py` locally with the keys from step 11a, copy `codes.txt` to `~/essay_data/cboe/`
   and run `11b_cboe_tests.py`, `12a_extract_near_iv.py` and `12_proxy_calibration.py` on WRDS, then `13_revision_checks.py`, `15_liquidity_split.py`, `16_second_revision.py`, `17_reversal_checks.py` and `14_compact_results.py`.
   Step 1 takes about one hour; the rest a few minutes.
2. Copy `~/essay_data/results/*` into `results/`, then run `python code/07_figure.py`.
3. Compile the paper: `cd paper && latexmk -pdf main.tex`.

Requirements: Python 3 with `pandas`, `numpy`, `pyarrow`, `linearmodels`, `matplotlib`, `wrds`; a WRDS account
with access to CRSP, OptionMetrics and the TAQ sample library.

## Data

CRSP, OptionMetrics and TAQ data are licensed through WRDS, and the Cboe Open-Close data through Cboe
DataShop; none of them is included in this repository.
Only code and aggregate results are shared.
