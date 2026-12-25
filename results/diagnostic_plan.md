# Diagnostic plan, 23 December 2026 (written before any of the estimates below was computed)

Question: are the tests of the essay the right ones, and is the effect small because the theory predicts a small effect, because
the data measure the hedged position badly, or because the test is badly aimed? Everything below is reported.

## A. The same strikes on the days around the expiration (20, 21)

The usual test in the literature (Ni, Pearson and Poteshman 2005) compares the expiration day with the days around it, for the
same options. The essay never did this. For each expiration E and each session d = E-4 ... E+4:
strikes of the expiring chain within 2% of the close of d-1, at least two; outcome: close of d within 0.25% (0.10%) of the strike;
regressor log(1 + open interest of the chain expiring at E at that strike), at the close of E-6, so that it precedes every day of
the window; stock x date effects, distance and round-number controls as in the main test, estimated separately for each d.
Days d other than 0 on which the stock has any expiration are dropped. Contrast: day 0 minus the mean of days +1..+4, and minus
the mean of -4..-1. Second version with open interest at the close of E-1, for days 0..+4 only.
Prediction: positive at 0, zero after the options are gone; before E, positive only as far as hedging starts early.
If the coefficients after E are as large as at E, the main result of the essay is not an expiration effect.

## B. The order that equation (3) sends to the auction (22)

P2 and P3 are tested with the size of the closing move and with its whole reversal. The model is about a SIGNED order, and P3
about the reversal of the hedging component only. At the closing midpoint M a dealer long N_k options at each strike has left to trade
H = -sum_k N_k [1(M > k) - Phi(ln(M/k)/s)], s = daily volatility x sqrt(10/390) (the ten minutes of indicative auction prices).
N_k is replaced by open interest; H is in percent of average daily volume; strikes within 5% of M.
Regressions on expiration days: closing move (bp, signed) on H; overnight return (bp, signed) on H. Date effects, clustering by
stock and date. Noise in M biases the first coefficient upwards, so the same H is computed with the open interest of the next
expiration at the same strikes, and with equal open interest at all strikes, and all enter together. The coefficient of interest is the
difference between expiring and next-expiration H. Predictions (long dealers): positive for the closing move, negative overnight.

## C. Form of the main test (23)

1. Dose: the model says that what matters is N relative to depth. (a) gradient by tercile, within date, of the open interest near
   the price relative to average volume; (b) regressor OI/ADV in levels (winsorised at 99%) in place of, and beside, log(1+OI).
2. Calls and puts separately. On single stocks end users are usually net sellers of calls, so dealers' long positions should be in calls.
3. The auction clears AT the strike: close within one cent of the strike, against the midpoint within one cent.
4. A window of 5% around the previous close, which lets in stocks with widely spaced strikes; by liquidity tercile.
5. By listing exchange and by year.
6. How much of the open interest can still be there at the close: volume on the expiration day over open interest at the same strike.

## D. Size implied by the model

Probability that the undistorted price falls in the band = band width x density at the strike. With band width equal to the price
impact of the net position, compute what the coefficient should be for plausible impact and net shares, and compare.

## E. Addendum, 25 December 2026 (written after days -4 ... +1 of test A were seen; nothing below has been estimated)

What was seen. With open interest at E-6 the coefficient on third Fridays is 0.81 on day 0 and 0.06 (0.17) on average after (before);
on the other expirations it is no larger on day 0 than on the days around. With open interest at E-1 the coefficient on day +1, when the
options no longer exist, is 0.73 against 0.93 on day 0 (third Fridays 0.35 against 1.20, others 0.97 against 0.70).
So on the other expirations the main test may pick up something that is not the expiration. Two candidates:
(i) open interest built in the last days sits at strikes where the price has just been, and short-term reversal brings it back there;
(ii) the next chain has its open interest at the same strikes and is hedged as well.

E1. Equally fresh open interest (24, 25). For d = -4 ... 0, regressor log(1 + open interest of the chain expiring at E at the close of d-1).
    Day 0 is the main test of the essay. Contrast: day 0 minus the mean of -4..-1; all, third Fridays, others. This is the decisive comparison.
E2. Path controls (25). Main specification plus (a) distance cells of 20 bp x quintile, within date, of the return over the previous day, and the
    same with the return over the previous five days; (b) number of the closes d-6..d-2 within 0.5% of the strike, and an indicator that the
    strike lies between their minimum and maximum; (c) dummies for multiples of 2.5, 25, 50 and 100. Days -4..+4.
E3. Days 0 and +1 with the open interest of the next chain at the same strike added (Fridays).
Rule. If the contrast in E1 is positive (t > 2) for third Fridays and not for the others, the claim of the essay is restricted to third Fridays
and the result on the other expirations is reported as not specific to the expiration.
E4. Added after test C was seen on day 0 and before any of this was estimated on another day. On day 0 open interest over average daily
    volume (levels, winsorised at 99%) explains the closes better than log(1 + open interest) (t 4.4 against 1.8 when both enter), and the
    closing price is within one cent of a high-open-interest strike more often than the closing midpoint is (0.14 pp for ten times more
    open interest, t 3.5). Both are post-hoc on day 0, so both are put through E1: same contrasts, regressors log(1 + OI) and OI/ADV,
    outcomes 0.25%, 0.10%, one cent at the closing price, one cent at the midpoint, and their difference.
E5. Third Fridays and other expirations differ in the stocks they contain. Third Fridays are therefore also split into stocks with weekly
    options (more than half of the stock's expirations of that year are not third Fridays) and stocks without.
E6. After E1-E5 were seen (written before estimation): on day 0, open interest over volume against the same measure for the next chain at the
    same strikes (Fridays); winsorising at 95% and at 99.9%; leaving out the quarterly third Fridays; leaving out the stock-days in the top
    decile of open interest over volume; stocks above and below the median of average daily dollar volume.

## F. Rows for the tables, 25 December 2026 (27)

Decision after A-E: the main test of the essay uses open interest over volume, next to log(1 + open interest), and is judged on day 0 net of
the eight days around it. Script 27 repeats with that regressor the checks that Table 2 already reported for the log: strikes at least
0.60% apart, volatility deciles, strikes inside and outside the band at the previous close, closing midpoint, distribution of the distance.

## G. Checks after a review, 25 December 2026 (30; written before estimation)

G1. In the table by day the difference for all expirations (0.84 pp) is larger than for third Fridays (0.76) and for the others (0.55).
    Suspected cause: open interest over volume is winsorised at the 99th percentile of each sample and day, so the cap differs. One cap
    everywhere: 21.56% of daily volume, the 99th percentile on the expiration day over all expirations.
G2. Strikes are chosen on each day within 2% of the close of the day before, so there is no look-ahead but the set changes. (a) Only
    stock-expirations present on all nine days; (b) only strikes that were also within 2% of the close of E-5, before the window.
G3. Is it depth, or the form of the regressor? Open interest in levels, alone and with open interest over volume; log(1 + OI) interacted
    with the log of open interest near the price and with the log of average daily volume. The model predicts a positive and a negative
    interaction of the same size. Then an interaction with the quoted half-spread.
G4. One cent: closes exactly at the strike; 2 and 5 cents; stocks with a closing spread of at most two cents and wider.

## H. Checks after a second review, 25 December 2026 (31, 32; written before estimation)

H1. Table 2, panel D: the coefficient of the logarithm in the joint regression was not multiplied by log 10 (0.15 should be 0.34 for the
    0.25% band and 0.04 should be 0.08 for the 0.10% band; same t). Corrected.
H2. Strikes fixed before the window: every quoted strike within 2% (5%) of the close of E-5, followed from -4 to +4 wherever the price
    goes, with distance bins out to 10%. Also strikes that are in the daily sample both on the expiration day and on day d (paired).
H3. The next expiration at the same strikes: the first version read a strike that was not quoted for the next expiration as open interest
    of zero. Now only strikes quoted for both expirations, same security, open interest of zero included, at least two strikes left. The
    Fridays on which nothing expires are estimated again with the same data.
H4. Form of the regressor. With an impact proportional to volatility over volume (Kyle) and a price density inversely proportional to
    volatility, volatility drops out and the probability of pinning is proportional to OI/ADV; with a square-root impact, to its square
    root. Alternatives: sqrt(OI/ADV), volatility x sqrt(OI/ADV), OI/ADV over volatility, and OI/ADV with its square root.
Not done: concentration of open interest across strikes. The model gives no sign for it.
