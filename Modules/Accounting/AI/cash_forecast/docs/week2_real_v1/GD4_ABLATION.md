# GD4 - Ablation study readiness

Real GD1-GD3 data; validation only. No fitted ablation models or scores.

## ABL1 - Remove AR/AP
MAIN has 110 designed features. Removing 35 AR/AP features leaves 75. Only 72 are conditionally available; the remaining 3 non-AR/AP features are missing. The AR/AP contribution cannot be measured without an approved full MAIN.

## ABL2 - Direct signed net cashflow
Real net labels were reconciled against inflow minus outflow. Signed net forecasts are not clipped at zero. Compare on the same approved feature set and origins; a coherent MAIN net distribution is required. Marginal quantile subtraction is invalid.

## Real pilot validation step rows
{'FOLD_1': 448, 'FOLD_2': 26, 'FOLD_3': 7}

Planned comparison groups: 324; actual scored groups: 0. No final test, no fabricated AR/AP, no formal improvement or acceptance result. G0/G1, missing features and joint uncertainty remain blockers. Weekly step groups are not cumulative 4/8/12-week results.
