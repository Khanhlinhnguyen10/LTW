# GD6 - Analysis of 20 actual validation errors

Ten large absolute errors per gross-flow target;
distinct account/origin pairs preferred.

Real validation errors selected diagnostically, not a representative random sample.

Detailed monetary amounts, dates and account IDs stay outside LTW in error_cases_real_private.csv.

Observed patterns are not established causal explanations.
Original AR/AP, balance and five hard-case requirements remain unverified.

| Target | Direction | Interval position | Observable pattern | Cases |
|---|---|---|---|---:|
| y_inflow | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 | 10 |
| y_outflow | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 | 10 |

Review source completeness, past-only history, extreme value effects and historical AR/AP if approved.

Do not tune on the reserved final test.
No rows imputed or fabricated.
