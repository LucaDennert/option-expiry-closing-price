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
