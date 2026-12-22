# Revision plan (written on 22 December 2026, before any of the revised estimates was computed)

The main specifications do not change. The revision corrects the construction of some variables, reports quantities the
first version left out, and adds a small number of checks. Every item is reported whatever the outcome.
The earlier estimates remain in the history of this repository.

## Corrections (all tables are re-estimated)

1. Open interest at expiration. The first extraction kept only rows with positive open interest and, when a strike had no
   row on the expiration day, used the previous report. A position closed on E-1 was therefore treated as still open.
   Now the reports of zero are kept and the previous report is never used. Chains with no report at all on the
   expiration day are excluded from both groups. The number of expirations whose max-OI strike changes is reported.
2. The previous report (implied volatility) is taken from the previous trading session, not the previous calendar day.
3. Expirations without usable implied volatilities (below 90% of open interest covered) have missing gamma; the first
   version gave them zero gamma and hence the lowest ranks.
4. Demand windows (E-5, E-1, E-6) are counted in trading sessions, not in available rows, and the strike must be the one
   used in the pinning test.
5. Cboe: the file of 25 November 2022 (early close) is added, and the transfer checks a hash of the keys.

## Quantities added

6. Table 3: the expiration effect at gamma ranks 0.1, 0.5, 0.9 and at the mean rank of treated observations, with 95%
   confidence intervals from the full covariance matrix. The coefficient on Exp alone is the effect at rank zero.

## Checks added

7. Closing-move size among optionable stocks with controls measured before the day (including the lagged spread).
8. Gamma and implied volatility: among expiring stock-days, the gamma-rank slope with controls for at-the-money implied
   volatility (linear and squared) and distance to the strike; with date x implied-volatility-decile effects; and with
   gamma recomputed at a common 30% volatility.
9. Pinning at the closing midpoint and between the midpoint and the close (main open-interest specification).
10. Pinning on the range of open-interest intensity where expiring and placebo stock-days of the same date overlap.
11. CRSP closing quotes compared also with the first TAQ quote after 16:00 (13 February 2009).

## Status of the calibrated proxy

The proxy calibration and its test are re-run on the corrected data with the same rule. Because open-interest building had
already been used on the 2016-2025 sample before the calibration, and because the data are now revised, the result is
exploratory and is described as such.

## Addendum, 22 December 2026: pinning by liquidity

Added after the revised estimates above were known, and written before this split was computed. The pinning sample is
divided within each date into three equal groups by 20-day average dollar volume (measured before the day). The main
open-interest specification is estimated in each group, with the open-interest rank of the full sample, for the closing
price and the closing midpoint (0.25% and 0.10% bands). The difference between the top and the bottom group is tested in
a pooled regression in which the three terms of interest are interacted with the group. All groups are reported, with the
number of expiring and placebo stock-days in each. No other split is tried.

## Second addendum, 22 December 2026 (written before the estimates below were computed)

A second outside reading of the essay raised further points. What will be done:

1. **Implied-volatility signal (Tables 7-9).** "IV up" compares the change in implied volatility at K* with the median
   over all stocks with the same expiration, including those whose K* is far from the price. In the test sample
   (previous close within 2% of K*) only about one expiration in ten is then "IV up", instead of about half. Rule fixed
   now: the median is taken over the expirations of the test sample with the same expiration date. Candidate (d) of the
   calibration gets the same correction. Nothing else changes, and the paper states what the first version gave. If
   the result of Table 7 disappears, that is what will be reported.
2. **Reversals (Table 6)** on optionable stocks only, as for the size of closing moves, and in a second version with the
   closing move net of the closing half-spread, sign(m) x max(|m| - half-spread, 0).
3. **Pinning**: the common-support estimates enter Table 2; the open-interest gradient on expiration days (placebo
   gradient plus difference) is reported with its standard error.
4. **Calibration**: standard errors of balanced accuracy, by bootstrap over stocks (1,000 draws).
5. **Counts quoted in the text** and the TAQ comparison are saved in results/.
6. **Model**: the linear approximation of the option's delta is replaced by the bounded delta at expiration.

Added after seeing item 2: on optionable stocks the closing move reverses more on expiration days, the opposite of what
the full sample gave. Expiring stocks are more liquid than the others, and reversal depends on liquidity, so one check is
added before drawing a conclusion: the slope of the closing move is allowed to differ by liquidity decile, and then also on
third Fridays (`17_reversal_checks.py`). All versions are reported in results/.

The third-Friday slope takes over the whole difference, so a last version separates the third Fridays of March, June,
September and December, when index futures expire and indices are rebalanced, from the others. No further version is tried.
