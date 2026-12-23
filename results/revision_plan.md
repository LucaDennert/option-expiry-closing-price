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

## Third addendum, 23 December 2026: comparing each stock with itself (written before the estimates were computed)

On ordinary Fridays the main specification compares stocks with weekly options with stocks without them (44,459 expiring
and 113,994 placebo stock-days), and on third Fridays there is almost no placebo (526). Stock fixed effects absorb the
level of each stock, not a different open-interest gradient. Three tests, all reported whatever the outcome
(`18_same_stock.py`):

1. **Decomposition of the main estimate** (same specification as column 3 of Table 2): without third Fridays; without third
   Fridays and only for stocks observed there both with and without expiring options.
2. **Same stocks, different days.** Stocks without weekly options (no weekly expiration in the previous 91 days, nor on the
   day): their third Fridays, when their options expire, against their other Fridays.
3. **Same stock, same day, different strikes.** One row per stock, date and strike within 2% of the previous close, at
   least two strikes. Outcome: close within 0.25% (0.10%) of that strike. Regressor: log(1 + open interest at the strike).
   Fixed effects for stock x date, so every characteristic of the stock on that day drops out; controls for the signed
   starting distance (10-bp bins x volatility tercile) and for round strikes (multiples of 1, 5, 10). Each stock-day has
   weight one. Standard errors clustered by stock and date.
   a. expiring strikes, zeros included; separately for third Fridays and other expirations;
   b. with the open interest of the next expiration at the same strike added (Fridays);
   c. the same regression on Fridays without expiring options, with the open interest of the next expiration, and the
      difference between (a) and (c), strikes with positive open interest only, for all stocks and for stocks observed in
      both states.

Test 3 is the cleanest and will be given the most weight. Open interest may still gather at salient strikes to which
prices are drawn for other reasons; (b) and (c) address this only in part.

Outcome of the third addendum: the main estimate comes from third Fridays (without them 0.5 pp, t = 0.5; same stocks,
third Fridays against their other Fridays, 4.3 pp, t = 6.1). The strike-level test finds pinning on all expirations and none
for open interest that expires later. It becomes the main test of the paper.

## Fourth addendum, 23 December 2026: corrections after a code audit (written before the estimates were re-run)

All tables are re-estimated once with these corrections:

1. Stock-days whose CRSP price is not a trade (flag other than TR, about 2%, mostly bid-ask averages) are excluded: their
   closing move is zero by construction.
2. Lags and leads require adjacent trading sessions; previous closes and overnight returns are adjusted for splits, overnight
   returns also for cash dividends.
3. Normal share volume, lagged market capitalisation and lagged spread are computed on the full CRSP panel before the
   sample filters, with the 2015 data for January 2016.
4. Ties in the largest open interest go to the lower strike for the placebo too; the OptionMetrics identifier chosen in step
   3 is kept in every later merge.
5. The one-week windows of January expirations are completed with the previous year's OptionMetrics table.
6. Russell reconstitution dates are the official ones; S&P 500 changes are dated at the close at which they take effect.
7. Movement away from the strike after the close is measured by the change in the distance to the strike.
8. Cboe: all series are used (no 70-day filter) and all codes are rebuilt from the raw files by one script.
9. Contrasts added: built with rising against built with falling implied volatility (Table 7); expiring stock-days alone in the
   last step to the close (Table 3); quarterly against other third Fridays (Table 6); candidate proxies on a common sample.
10. Strike-level test, two robustness checks: the closing midpoint as the outcome, and strikes at least 0.60% apart, so that the
    0.25% bands do not overlap.

## Fifth addendum, 23 December 2026: what kind of clustering (written before the estimates were computed)

A further outside reading asks whether the closes cluster at the strike because prices move there or because prices that start
there stay, and notes that the average reduction in distance does not respond to open interest in the across-stock test.
Within the strike-level test (`19_strike_distance.py`), all reported whatever the outcome:

1. the open-interest gradient separately for strikes already within 0.25% of the previous close (staying) and for the others
   (entering);
2. the gradient for each interval of the final distance (0-10, 10-25, 25-50, 50-100, 100-200, above 200 bp);
3. the gradient of the reduction in distance (bp), also against the open interest of the next expiration;
4. deciles of past volatility, or of implied volatility, in place of terciles in the distance controls.

Outcome of the fourth and fifth addenda: the corrections change no conclusion. The strike-level estimate is 0.93 pp for ten times
more open interest (t = 6.2), the same at the closing midpoint and with bands that do not overlap. The effect is present both for
strikes at which the price already was (1.42 pp) and for the others (0.89 pp). The additional closes within 0.25% of the strike
come from distances of 1-2%. The average distance falls by 0.5 bp (standard error 1.1), so it does not respond measurably.
Deciles of volatility in place of terciles leave the estimate unchanged. Table numbers in this file refer to the version of the
paper at the time of writing.
