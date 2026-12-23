# Calibration of the dealer-position proxy (fixed before any result was computed, 20 December 2026)

Goal: choose the open-interest/implied-volatility proxy that best predicts the direction of customer demand at the
max-OI strike K*, using signed volume as the benchmark, and test the chosen proxy once on the main sample.

Calibration sample: expiring stock-days of July-December 2022 matched to the Cboe Open-Close Volume Summary (C1),
restricted to expirations with non-zero customer opening volume at K* over the five trading days before expiration.
Target: customers were net opening buyers at K* (calls + puts) over E-5..E-1.

Candidates (each predicts "customers bought" when true):
  (a) open interest at K* grew by more than 10% of its final level between the closes of E-6 and E-1;
  (b) (a) and the implied volatility of the K* contracts rose relative to the median change across stocks with the
      same expiration (the proxy of Table 8 of the paper);
  (c) (a) and the open interest added in calls exceeded the open interest added in puts;
  (d) the average implied volatility of the expiring contracts with strikes within 5% of K* rose between E-6 and E-1
      relative to the median change across stocks with the same expiration.

Criterion: balanced accuracy (mean of the true-positive and true-negative rates). The candidate with the highest
balanced accuracy is chosen. If no candidate exceeds 55%, no proxy is chosen and the test below is not run.

Test (run once, reported whatever the outcome): the specification of Table 8 (expiring stock-days, previous close
within 2% of K*, distance x volatility, stock and date fixed effects, standard errors clustered by stock and date),
pin25 and pin10 on OI rank, the chosen signal and their interaction, on 2016 - August 2025 excluding July-December 2022.

Amendment (same day, before the plan's test was reported): in the first run candidate (d) could not be evaluated
because the implied volatility of the expiring contracts is not reported on the expiration day itself, and the code
required the path to end on that day. The code was corrected to count back from E-1, and the calibration and the
test were run again on all four candidates. The first run gave 55.1% (a), 50.0% (b) and
53.0% (c); results/table9_calibration.json holds the current estimates. Later corrections to the data and to
the implied-volatility signals are listed in results/revision_plan.md.
