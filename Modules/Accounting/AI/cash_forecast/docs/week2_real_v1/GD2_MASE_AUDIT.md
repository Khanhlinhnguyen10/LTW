# GD2 - MASE Outlier Audit

## 1. Scope

- Task: ACC-AI-02 Cash Flow Forecasting
- Member: TV5
- Dataset: Real Berka conditional pilot
- Fold: FOLD_1
- Horizon: 8 weeks
- Target: inflow_actual
- Method: B1 Seasonal Naive
- Evaluated samples: 12

## 2. Formula verification

| Metric | Value |
|---|---:|
| Original MASE | 87.861189384745 |
| Recomputed MASE | 87.861189384745 |
| Formula verification | PASS |

The original reported MASE was successfully reproduced
using the real validation predictions and train-only
account-specific seasonal scaling.

## 3. Extreme scaled error

| Metric | Value |
|---|---:|
| Train scale | 42.572727 |
| Absolute forecast error | 44034.800000 |
| Scaled error | 1034.342943 |
| Median scaled error | 1.594365 |
| Contribution to total scaled error | 98.10% |

One observation contributes almost all of the summed
scaled errors because its historical naive error scale
is small relative to its forecast error.

This explains the high observed MASE mathematically.
The underlying business cause of the actual cashflow
change has not yet been verified.

## 4. Sensitivity analysis

MASE without the largest scaled error:
1.817394

This result is diagnostic only. No observation has
been removed from the dataset or original evaluation.
The original MASE of 87.861189 remains unchanged.

## 5. Conclusion and limitations

- MASE implementation: reproducibility PASS.
- Original B1 results retained.
- No modification of training or validation samples.
- No final-test evaluation.
- No official model acceptance claimed.
- G0/G1 and official training remain pending.
- This case may be used for later real-error analysis.
- Dataset license and approval must be reviewed before sharing.

## 6. Evidence

CSV: reports/week2_real_v1/gd2_mase_audit.csv

CSV SHA256: baafe02fb4a411e456834840c4237a5a71d2496816bfd9a1a226ac8135097445

The original 32 evidence files and their existing
SHA256 manifest remain unchanged. This report and its
CSV are supplementary engineering evidence.
