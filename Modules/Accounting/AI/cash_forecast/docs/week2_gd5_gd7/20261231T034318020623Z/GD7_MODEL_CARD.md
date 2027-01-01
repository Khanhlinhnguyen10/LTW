# GD7 - Model Card: ACC-AI-02 Cash Forecast Pilot B

## 1. Model and intended use

LightGBM quantile regression P10/P50/P90 on Berka account proxies.

Academic validation-only weekly cash-flow experiment.
Not an approved ERP production model, treasury decision tool or official 110-feature MAIN.

Source run: 20261231T034318020623Z.
Fixed seeds: [42, 102, 2026].
Training rounds: 100.

Actual saved checkpoints: 1125 across MAIN72, rolling ablation and direct net.
All checkpoint SHA256 hashes verified.

Checkpoint list: source run checkpoint_hashes.csv.
Model binaries remain local.

## 2. Data and evaluation

481 common weekly-step rows per target.
15 scored account proxies out of 20 candidates.

Validation rows by fold: {'FOLD_1': np.int64(448), 'FOLD_2': np.int64(26), 'FOLD_3': np.int64(7)}.
Scored fold-step groups: 25.
Abstained groups: 11.

No verified independent business entities, point-in-time invoice history, external balances or currency.

No final holdout evaluation.

72 of 110 features:
- 14 lag features.
- 48 rolling features.
- 4 missingness features.
- 6 calendar features.

The other 38 features remain unavailable.

Data-use permission was user-confirmed, not independently verified.
Official G0/G1 pending.

## 3. Model performance

| Target | WAPE % | MAE | MASE | Coverage80 % |
|---|---:|---:|---:|---:|
| y_inflow | 90.13 | 7568.68 | 2.03 | 80.46 |
| y_outflow | 72.54 | 5344.87 | 0.64 | 56.96 |

## 4. Baselines and ablation

B1 Seasonal Naive and Mean4 substitute compared on common validation rows.

Original AR/AP B2 not evaluated.

ABL1 removes 48 rolling features, not AR/AP.

ABL2 compares direct signed net to the difference of gross P50s as point forecasts only.

## 5. Uncertainty

See GD5_CONFIDENCE_INTERVAL.md and confidence_intervals95.csv for conditional 95% validation diagnostics.

Three identical seed predictions do not provide independent samples.

Outflow coverage is below the draft 70% minimum.

## 6. Error analysis and restrictions

20 observed validation errors reviewed in GD6.
Case-level monetary data remains local.

No cumulative horizon quantile aggregation, coherent net interval, ending-balance forecast or official G1 approval.

Require verified AR/AP and balances, approved split and block policy, and an untouched holdout before deployment or official claims.

## 7. Reproducibility

See source run_manifest.json, quality_review_manifest.json, checkpoint_hashes.csv, and this phase run_manifest.json.

No retrospective tuning or modification to original model checkpoints was performed.
