import numpy as np
import pandas as pd
from .common import OLD, ORIGINAL_GD57, MAIN, RUN, SEEDS, need, fmt

def build_model_card(ctx):
    pred, n, accounts, config, cp = ctx.pred, ctx.n, ctx.accounts, ctx.config, ctx.cp
    cases = pd.read_csv(ORIGINAL_GD57 / "error_cases_redacted.csv")
    print("\n===== GD7 - PREPARE MODEL CARD =====")

    quality = pd.read_csv(
        OLD / "quality_review/quality_metrics.csv"
    )

    ready = pd.read_csv(
        OLD / "readiness.csv"
    )

    scored = ready[
        ready.status == "SCORED"
    ]

    main_quality = quality[
        (quality.method == MAIN)
        & (quality.seed == 42)
    ]

    need(
        len(main_quality) == 2,
        "Invalid quality evidence"
    )

    for r in main_quality.itertuples():

        g = pred[MAIN, r.target]

        value = (
            np.abs(g.actual-g.p50).sum()
            / np.abs(g.actual).sum()
        )

        need(
            np.isclose(value, r.wape),
            "Quality WAPE mismatch"
        )

    fcounts = (
        scored.groupby("fold").val_count.sum()
        if "val_count" in scored
        else scored.groupby("fold").n_val.sum()
    )

    # GD7 MODEL CARD

    lines = [
        "# GD7 - Model Card: ACC-AI-02 Cash Forecast Pilot B",
        "",
        "## 1. Model and intended use",
        "",
        "LightGBM quantile regression P10/P50/P90 on "
        "Berka account proxies.",
        "",
        "Academic validation-only weekly cash-flow experiment.",
        "Not an approved ERP production model, treasury decision "
        "tool or official 110-feature MAIN.",
        "",
        f"Source run: {RUN}.",
        f"Fixed seeds: {list(SEEDS)}.",
        f"Training rounds: {config['num_boost_round']}.",
        "",
        f"Actual saved checkpoints: {len(cp)} across MAIN72, "
        "rolling ablation and direct net.",
        "All checkpoint SHA256 hashes verified.",
        "",
        "Checkpoint list: source run checkpoint_hashes.csv.",
        "Model binaries remain local.",
        "",
        "## 2. Data and evaluation",
        "",
        f"{n} common weekly-step rows per target.",
        f"{len(accounts)} scored account proxies out of 20 candidates.",
        "",
        f"Validation rows by fold: {dict(fcounts)}.",
        f"Scored fold-step groups: {len(scored)}.",
        f"Abstained groups: {len(ready)-len(scored)}.",
        "",
        "No verified independent business entities, point-in-time "
        "invoice history, external balances or currency.",
        "",
        "No final holdout evaluation.",
        "",
        "72 of 110 features:",
        "- 14 lag features.",
        "- 48 rolling features.",
        "- 4 missingness features.",
        "- 6 calendar features.",
        "",
        "The other 38 features remain unavailable.",
        "",
        "Data-use permission was user-confirmed, "
        "not independently verified.",
        "Official G0/G1 pending.",
        "",
        "## 3. Model performance",
        "",
        "| Target | WAPE % | MAE | MASE | Coverage80 % |",
        "|---|---:|---:|---:|---:|"
    ]

    for r in main_quality.itertuples():

        lines.append(
            f"| {r.target} | {fmt(100*r.wape)} | "
            f"{fmt(r.mae)} | {fmt(r.mase)} | "
            f"{fmt(100*r.coverage80)} |"
        )

    lines += [
        "",
        "## 4. Baselines and ablation",
        "",
        "B1 Seasonal Naive and Mean4 substitute compared "
        "on common validation rows.",
        "",
        "Original AR/AP B2 not evaluated.",
        "",
        "ABL1 removes 48 rolling features, not AR/AP.",
        "",
        "ABL2 compares direct signed net to the difference "
        "of gross P50s as point forecasts only.",
        "",
        "## 5. Uncertainty",
        "",
        "See GD5_CONFIDENCE_INTERVAL.md and "
        "confidence_intervals95.csv for conditional "
        "95% validation diagnostics.",
        "",
        "Three identical seed predictions do not provide "
        "independent samples.",
        "",
        "Outflow coverage is below the draft 70% minimum.",
        "",
        "## 6. Error analysis and restrictions",
        "",
        f"{len(cases)} observed validation errors reviewed in GD6.",
        "Case-level monetary data remains local.",
        "",
        "No cumulative horizon quantile aggregation, "
        "coherent net interval, ending-balance forecast "
        "or official G1 approval.",
        "",
        "Require verified AR/AP and balances, approved split "
        "and block policy, and an untouched holdout before "
        "deployment or official claims.",
        "",
        "## 7. Reproducibility",
        "",
        "See source run_manifest.json, quality_review_manifest.json, "
        "checkpoint_hashes.csv, and this phase run_manifest.json.",
        "",
        "No retrospective tuning or modification to "
        "original model checkpoints was performed."
    ]
    return "\n".join(lines)+"\n", pd.DataFrame({"fold": fcounts.index, "n_scored": fcounts.values})

