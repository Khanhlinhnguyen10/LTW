# GD5 - Exploratory 95% confidence intervals

Paired account-proxy and origin-time-block bootstrap;
2,000 replicates per block length.

Resample eligible account proxies globally and non-overlapping 4-week blocks within each fixed validation fold; 6-week sensitivity.

One model seed only because all three matched exactly.
Percentile interval: 2.5% and 97.5%.

No final test, no refitting; fixed validation-selected baseline.
No independence or formal coverage guarantee.

Draft R21 block policy remains unapproved.
Overlapping horizons and three imbalanced folds limit inference.

Sparse or unstable slices abstain.
20 rows, 3 proxies, 2 occupied blocks and 90% valid draws are local diagnostic rules.

| Target | Reference | Candidate | Relative WAPE improvement % | 95% interval | Status |
|---|---|---|---:|---|---|
| y_inflow | PILOT_B1 | PILOT_MAIN72 | 17.14 | [-8.89, 35.81] | EXPLORATORY_CI |
| y_inflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 30.83 | [8.39, 45.43] | EXPLORATORY_CI |
| y_outflow | PILOT_B1 | PILOT_MAIN72 | 23.36 | [6.85, 38.67] | EXPLORATORY_CI |
| y_outflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 31.14 | [6.54, 51.11] | EXPLORATORY_CI |
| y_inflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 3.22 | [-2.83, 6.91] | EXPLORATORY_CI |
| y_outflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 1.86 | [-7.78, 7.03] | EXPLORATORY_CI |
| y_net | PILOT_MAIN72_NET_POINT | PILOT_ABL2_DIRECT_NET_POINT | 1.40 | [-5.93, 22.11] | EXPLORATORY_CI |

Intervals describe fixed-model validation performance, not a formal G1 or deployment decision.

P10-P90 are 80% prediction intervals, not 95% confidence intervals.
Weekly steps 4/8/12 are not cumulative horizons.
