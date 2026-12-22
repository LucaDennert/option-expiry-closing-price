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
