# Do Expiring Options Pull the Closing Price to the Strike?

Essay for **21048 Market Structure and Information-Based Models** (Università Bocconi, a.y. 2026–2027).
Author: Luca Dennert.

The closing-auction price decides which expiring US equity options are exercised, and dealers who hedge those options trade in
the same auction. A reduced-form model based on Kyle (1985) predicts that the close is pulled to the strike when the hedged
position is large relative to the depth of the market. The empirical part compares strikes of the same stock on the same day,
on the expiration day and on the eight trading days around it (CRSP and OptionMetrics, 2016 - Aug 2025).

**Main results**

- A strike at the 90th percentile of expiring open interest over the stock's daily volume attracts the close within 0.25% more
  often than one at the 10th: 0.95 pp on the expiration day, 0.84 pp more than on the eight days around it (t = 6.0), on an
  average of 9.2%. Open interest at the same strikes that expires at the next date has no effect.
- With the strikes fixed five days before the expiration the difference is 0.43 pp on an average of 5.1% (t = 4.3).
- Third Fridays 0.94 pp (t = 5.1); other expirations 0.55 pp (t = 2.5). With the logarithm of open interest the difference
  from the days around is 0.14 pp (t = 0.7) for the other expirations, so the evidence for them is weaker.
- Most of the clustering is already in the closing midpoint. The last step, from the midpoint to the closing price, adds closes
  within one cent of the strike on expiration days only (0.12 pp, t = 3.0), many of them exactly at the strike.
- The direction of the closing move and its overnight reversal do not differ from what open interest that expires later predicts.
- The size is within the range implied by the model for plausible price impact and net positions (0.25 to 2.9 pp).
- The sign of dealer positions could not be recovered from prices and open interest (check on Cboe Open-Close signed volume,
  C1, Jul-Dec 2022: best balanced accuracy 55.1%, s.e. 1.0).

The main test uses open interest over volume, the measure implied by the model; it was adopted after estimating it on the expiration
day, before looking at the days around it and at the next expiration. `results/diagnostic_plan.md` documents the order of the tests, and

`results/revision_plan.md` the corrections and checks of the earlier December 2026 revisions; each part was written before
the estimates it describes were computed, except where it says otherwise.

The paper is in [`paper/main.pdf`](paper/main.pdf).

## Repository structure

```
code/
  01_extract.py            raw data from WRDS (CRSP v2 daily, OptionMetrics IvyDB US, link tables)
  02_build_expiries.py     open interest by strike, Black-Scholes gamma, max-OI strike per expiration
  03_build_panel.py        stock-day panel: closing-move proxy, overnight return, gamma intensity
  04_checks.py             data checks (Appendix F)
  05_analysis.py           descriptive statistics (Table 1), SPX expirations (Table 14), first pass by gamma
                           intensity (not in the paper)
  06_proxy_validation.py   CRSP closing quotes vs TAQ, 13 Feb 2009 (Table 6)
  07_figure.py             Figure 1
  08_robustness.py         across stocks: starting-distance controls and OI-based placebo gradient (Table 7), all-stock
                           reversal slopes; its sample code is executed by 10-13, 15-19 and 21-27
  09_extract_demand.py     open interest and implied volatility at K* in the 10 days before expiration;
                           share of expiring open interest in adjusted contracts
  10_demand_tests.py       demand-proxy test (Table 11), adjusted-contract and index-event exclusions
  11a_export_keys.py       expiring stock-days of Jul-Dec 2022 with their max-OI strikes (for the Cboe check)
  11_cboe_openclose.py     local processing of the Cboe Open-Close Volume Summary (C1, 1-minute files):
                           market makers' net position and customers' opening flow at K*
  11b_cboe_tests.py        Cboe check of the demand proxy and of pinning by market makers' net flow (Table 12)
  12a_extract_near_iv.py   implied volatility of the expiring strikes within 5% of K* (calibration candidate d)
  12_proxy_calibration.py  calibration of the dealer-position proxy on Cboe signed volume and pinning test
                           (Table 13; plan in results/calibration_plan.md)
  13_revision_checks.py    average expiration effect (Table 8), implied volatility (Table 9), closing midpoint
                           across stocks (not in the paper)
  15_liquidity_split.py    pinning by liquidity tercile (not in the paper)
  16_second_revision.py    sample counts quoted in the text, gradients on expiration days and common support (Table 7)
  17_reversal_checks.py    overnight reversals (Table 10)
  18_same_stock.py         strikes of the same stock on the same day, logarithm of open interest (Table 2, panel D); across
                           stocks without third Fridays, and stocks without weekly options (Table 7, columns 5-6)
  19_strike_distance.py    the same test: staying and entering, distribution of the final distance (logarithm; not in the paper)
  20_extract_oi_before.py  open interest by strike six sessions before each expiration
  diag_common.py           sample and estimator shared by 21-27
  21_event_time.py         days around the expiration with open interest fixed at E-6 and at E-1
  22_signed_auction.py     order left for the auction, closing move, overnight return (Table 5)
  23_main_test_forms.py    open interest over volume, calls and puts, one-cent closes, years, wider window (Table 2)
  24_extract_oi_days.py    open interest by strike on each of the four sessions before E
  25_fresh_oi.py           days -4 to +4 with equally recent open interest (Table 3, Figure 1)
  26_level_checks.py       winsorising, subsamples (footnote to Table 2)
  27_volume_table.py       remaining rows of Tables 2 and 4
  28_export_diagnostics.py CSV files for the repository
  30_review_checks.py      one winsorising threshold, fixed set of expirations, role of volume, closes exactly at the strike (Table 4)
  31_extract_next_chain.py the next expiration on Fridays, strikes without open interest included
  32_second_review.py      strikes fixed at the close of E-5 (Table 3), next expiration (Table 2, panel B), functional form
  29_model_size.py         effect implied by the model (Section 6.6; no data needed)
  14_compact_results.py    drops nuisance coefficients and rounds the files in results/ (run last)
results/                   estimation output (aggregate statistics only)
paper/                     LaTeX source, bibliography, figure and compiled PDF
```

## Replication

1. On the WRDS cloud (the scripts read and write `~/essay_data/`), run in this order: `01` to `06`, `08`,
   `09_extract_demand.py`, `09_extract_demand.py --january`, `10`, `11a`, `12a_extract_near_iv.py`, `13`, `15` to `27`, `30` to `32`, `28`.
   For Tables 12-13, download the Cboe Open-Close Volume Summary (C1, 1-minute, Jul-Dec 2022) from Cboe DataShop
   (free academic trial, available on request), run
   `python 11_cboe_openclose.py <cboe_folder> keys.txt` locally with the keys written by `11a`, copy `codes.txt` to
   `~/essay_data/cboe/`, and run `11b` and `12` on WRDS. Run `14_compact_results.py` last.
   The extraction (`01`, `09`, `12a`, `20`, `24`, `31`) takes a few hours; the rest about three hours. Steps `21` to `27`, `30` and `32` need up to
   20 GB of memory, so run them one at a time.
2. Copy `~/essay_data/results_repo/*` into `results/`, then run `python code/07_figure.py`.
3. Compile the paper: `cd paper && latexmk -pdf main.tex`.

Requirements: Python 3 with `pandas`, `numpy`, `scipy`, `pyarrow`, `linearmodels`, `matplotlib`, `wrds`; a WRDS account
with access to CRSP, OptionMetrics and the TAQ sample library.

## Data

CRSP, OptionMetrics and TAQ data are licensed through WRDS, and the Cboe Open-Close data through Cboe
DataShop; none of them is included in this repository.
Only code and aggregate results are shared.
