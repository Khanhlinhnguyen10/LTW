# GD2 - Real-data baseline diagnostic

B1 uses real Berka validation windows, cumulative 4/8/12-week flows, seasonal 52-week or recursive 4-week references. MASE uses per-account, horizon-specific cumulative train-only scale; undefined scales are omitted with counts. P10/P90 use method-specific training residual quantiles, only when at least 20 residuals exist (unapproved pilot rule). These are descriptive pilot scores, not formal acceptance. B2 abstains: historical linked AR/AP and settlement snapshots missing. No strongest baseline or final-test score. No cross-dataset merge.
