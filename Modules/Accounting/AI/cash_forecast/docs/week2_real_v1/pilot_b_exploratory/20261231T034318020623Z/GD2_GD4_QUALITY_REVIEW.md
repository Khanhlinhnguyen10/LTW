# GD2-GD4 Quality Review

Scope: EXPLORATORY REAL BERKA 72-FEATURE PILOT.

Model checkpoints: 1125.
Checkpoint and evidence SHA256 verified.
All comparisons use paired validation samples.

## GD2 - Baseline comparison

- y_inflow: best baseline PILOT_B1; MAIN72 relative WAPE improvement 17.14%.
- y_outflow: best baseline PILOT_B1; MAIN72 relative WAPE improvement 23.36%.

## GD3 - Prediction quality

- y_inflow: WAPE 90.13%; MAE 7568.68; coverage80 80.46%.
- y_outflow: WAPE 72.54%; MAE 5344.87; coverage80 56.96%.

## GD4 - Ablation comparison

- GD4_REMOVE_ROLLING, y_inflow: relative improvement 3.22%; better method: PILOT_MAIN72.
- GD4_REMOVE_ROLLING, y_outflow: relative improvement 1.86%; better method: PILOT_MAIN72.
- GD4_DIRECT_NET, y_net: relative improvement 1.40%; better method: PILOT_ABL2_DIRECT_NET_POINT.

## Limitations and conclusion

- Metrics are weekly-step validation diagnostics.
- 481 scored rows are not independent observations.
- Validation folds are highly imbalanced.
- Three model seeds do not establish independent evidence.
- Point net comparisons do not establish net interval quality.
- Draft thresholds are diagnostic, not formally approved gates.
- No confidence intervals or statistical significance claims.
- GD5 confidence intervals remain pending.
- Original AR/AP B2 and 110-feature MAIN remain incomplete.
- Final test not evaluated.
- Formal G0/G1 approval not verified.

Quality review completed for the exploratory pilot.
