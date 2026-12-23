# Should Options Settle at the Close? Expiration hedging and the design of the closing auction

Essay for **21048 Market Structure and Information-Based Models** (Università Bocconi, a.y. 2026–2027).
Author: Luca Dennert.

The closing-auction price decides which expiring US equity options are exercised, and the hedging of those options sends
order flow into it. The essay asks whether this is a sound design. A reduced-form auction model based on Kyle (1985)
gives the predictions; the empirical part tests them on CRSP and OptionMetrics (2016 - Aug 2025) and checks proxies for
dealer positions against Cboe Open-Close signed volume (C1, Jul-Dec 2022).

**Main results**

- Main test: strikes of the same stock on the same day (stock x date fixed effects). Ten times more expiring open interest
  raises the probability of closing within 0.25% of a strike by 0.9 pp (t = 6.2), on an average of 9.2%. Open interest at the
  same strikes that expires at the next date has no effect.
- The effect is local: the additional closes near the strike come from distances of 1-2%, and the average distance does not
  change measurably. Prices both stay at the strike and reach it.
- All of it is visible at the closing midpoint, before the auction clears.
- Across stocks (max-open-interest strike against a strike that does not expire) the open-interest gradient is 3.5 pp
  steeper on expiration days (t = 6.1), but this comes from third Fridays: 0.5 pp (t = 0.5) without them. For stocks without
  weekly options, third Fridays against their own other Fridays give 4.3 pp (t = 6.0).
- Among optionable stocks closing moves are about 0.3 bp smaller when options expire. Their relation with gamma is not
  distinguishable from zero once implied volatility is controlled for.
- Closing moves reverse overnight by 41% on other days and 47% on expiration days (t = -2.4). The difference comes mainly from
  the quarterly third Fridays, when index futures expire too.
- Pinning is not visible where open interest was built while implied volatility rose, but signed volume does not support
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
  05_analysis.py           descriptive statistics (Table 1), first pass by gamma intensity (Table 12),
                           SPX expirations (Table 14)
  06_proxy_validation.py   CRSP closing quotes vs TAQ, 13 Feb 2009 (Table 11)
  07_figure.py             Figure 1
  08_robustness.py         across stocks: starting-distance controls and OI-based placebo gradient (Table 3), all-stock
                           reversal slopes; its sample code is executed by 10-13 and 15-19
  09_extract_demand.py     open interest and implied volatility at K* in the 10 days before expiration;
                           share of expiring open interest in adjusted contracts
  10_demand_tests.py       demand-proxy test (Table 8), adjusted-contract and index-event exclusions
  11a_export_keys.py       expiring stock-days of Jul-Dec 2022 with their max-OI strikes (for the Cboe check)
  11_cboe_openclose.py     local processing of the Cboe Open-Close Volume Summary (C1, 1-minute files):
                           market makers' net position and customers' opening flow at K*
  11b_cboe_tests.py        Cboe check of the demand proxy and of pinning by market makers' net flow (Table 9)
  12a_extract_near_iv.py   implied volatility of the expiring strikes within 5% of K* (calibration candidate d)
  12_proxy_calibration.py  calibration of the dealer-position proxy on Cboe signed volume and pinning test
                           (Table 10; plan in results/calibration_plan.md)
  13_revision_checks.py    closing midpoint across stocks (Table 4, panel B), average expiration effect (Table 5),
                           implied volatility (Table 6)
  15_liquidity_split.py    pinning by liquidity tercile (Table 13)
  16_second_revision.py    sample counts quoted in the text, gradients on expiration days and common support (Table 3)
  17_reversal_checks.py    overnight reversals (Table 7)
  18_same_stock.py         main test: strikes of the same stock on the same day (Table 2, Table 4 panel A); across
                           stocks without third Fridays, and stocks without weekly options (Table 3, columns 5-6)
  19_strike_distance.py    main test: staying and entering, distribution of the final distance, volatility deciles
                           (Table 2, Figure 1)
  14_compact_results.py    drops nuisance coefficients and rounds the files in results/ (run last)
results/                   estimation output (aggregate statistics only)
paper/                     LaTeX source, bibliography, figure and compiled PDF
```

## Replication

1. On the WRDS cloud (the scripts read and write `~/essay_data/`), run in this order: `01` to `06`, `08`,
   `09_extract_demand.py`, `09_extract_demand.py --january`, `10`, `11a`, `12a_extract_near_iv.py`, `13`, `15` to `19`.
   For Tables 9-10, download the Cboe Open-Close Volume Summary (C1, 1-minute, Jul-Dec 2022) from Cboe DataShop
   (free academic trial, available on request), run
   `python 11_cboe_openclose.py <cboe_folder> keys.txt` locally with the keys written by `11a`, copy `codes.txt` to
   `~/essay_data/cboe/`, and run `11b` and `12` on WRDS. Run `14_compact_results.py` last.
   The extraction (`01`, `09`, `12a`) takes a few hours; the rest about one hour.
2. Copy `~/essay_data/results_repo/*` into `results/`, then run `python code/07_figure.py`.
3. Compile the paper: `cd paper && latexmk -pdf main.tex`.

Requirements: Python 3 with `pandas`, `numpy`, `pyarrow`, `linearmodels`, `matplotlib`, `wrds`; a WRDS account
with access to CRSP, OptionMetrics and the TAQ sample library.

## Data

CRSP, OptionMetrics and TAQ data are licensed through WRDS, and the Cboe Open-Close data through Cboe
DataShop; none of them is included in this repository.
Only code and aggregate results are shared.
