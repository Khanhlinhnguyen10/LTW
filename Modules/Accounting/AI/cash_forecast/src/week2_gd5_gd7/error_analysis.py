import numpy as np
import pandas as pd
from .common import D, GROSS, MAIN, B1, KEY, need

def analyze_errors(ctx):
    meta, pred, n = ctx.meta, ctx.pred, ctx.n
    print("\n===== GD6 - REAL ERROR ANALYSIS =====")

    features = pd.read_csv(
        D / "features.csv",
        usecols=[
            "sample_id",
            "inflow_rolling_mean_04",
            "outflow_rolling_mean_04"
        ]
    )

    feat = meta[["sample_id"]].merge(
        features,
        on="sample_id",
        validate="many_to_one"
    )

    need(
        len(feat) == n,
        "Missing history features"
    )

    cases = []

    used_origins = set()
    used_samples = set()

    for target in GROSS:

        g = pred[MAIN, target].copy()

        for col in [
            "account_id",
            "origin_week_end",
            "target_week_end"
        ]:
            g[col] = meta[col]

        g["recent_mean4"] = feat[
            (
                "inflow"
                if target == "y_inflow"
                else "outflow"
            ) + "_rolling_mean_04"
        ]

        g["baseline_b1_p50"] = pred[B1, target].p50

        g["abs_error"] = (
            g.actual-g.p50
        ).abs()

        g = g[g.abs_error > 0].sort_values(
            ["abs_error", *KEY],
            ascending=[False, True, True, True]
        )

        picked = 0

        # Prefer distinct forecasting origins.
        # If insufficient, allow another step from
        # an existing origin but never duplicate the sample.

        for distinct_origin in (True, False):

            for r in g.itertuples(index=False):

                k = (r.fold, r.sample_id)

                org = (
                    r.fold,
                    r.account_id,
                    r.origin_week_end
                )

                if (
                    k in used_samples
                    or (
                        distinct_origin
                        and org in used_origins
                    )
                ):
                    continue

                repeat = org in used_origins

                side = (
                    "UNDERFORECAST"
                    if r.p50 < r.actual
                    else "OVERFORECAST"
                )

                interval = (
                    "ABOVE_P90"
                    if r.actual > r.p90
                    else "BELOW_P10"
                    if r.actual < r.p10
                    else "WITHIN_P10_P90"
                )

                hist = r.recent_mean4

                if r.actual == 0:

                    pattern = "ZERO_ACTUAL"

                elif r.p50 == 0:

                    pattern = "ZERO_POINT_FORECAST"

                elif pd.notna(hist) and hist == 0:

                    pattern = "POSITIVE_ACTUAL_AFTER_ZERO_MEAN4"

                elif (
                    pd.notna(hist)
                    and hist > 0
                    and r.actual > 2*hist
                ):

                    pattern = "ACTUAL_ABOVE_2X_MEAN4"

                elif (
                    pd.notna(hist)
                    and hist > 0
                    and r.actual < .5*hist
                ):

                    pattern = "ACTUAL_BELOW_HALF_MEAN4"

                else:

                    pattern = "OTHER_LARGE_POINT_ERROR"

                cases.append(dict(
                    case_id=f"E{len(cases)+1:02d}",
                    target=target,
                    fold=r.fold,
                    step=r.step,
                    sample_id=r.sample_id,
                    account_id=r.account_id,
                    origin_week_end=r.origin_week_end,
                    target_week_end=r.target_week_end,
                    actual=r.actual,
                    p10=r.p10,
                    p50=r.p50,
                    p90=r.p90,
                    abs_error=r.abs_error,
                    baseline_b1_p50=r.baseline_b1_p50,
                    baseline_b1_abs_error=abs(
                        r.actual-r.baseline_b1_p50
                    ),
                    relative_abs_error=(
                        r.abs_error/abs(r.actual)
                        if r.actual != 0
                        else np.nan
                    ),
                    recent_mean4=hist,
                    direction=side,
                    interval_position=interval,
                    observed_pattern=pattern,
                    repeated_origin=repeat,
                    follow_up=(
                        "Check lag/history, transaction completeness "
                        "and missing AR/AP; cause unverified"
                    )
                ))

                used_samples.add(k)
                used_origins.add(org)

                picked += 1

                if picked == 10:
                    break

            if picked == 10:
                break

        need(
            picked == 10,
            "Fewer than 10 distinct nonzero-error cases for "+target
        )

    cases = pd.DataFrame(cases)

    redacted = cases[
        [
            "case_id",
            "target",
            "fold",
            "step",
            "direction",
            "interval_position",
            "observed_pattern",
            "repeated_origin",
            "follow_up"
        ]
    ]

    error_summary = cases.groupby(
        [
            "target",
            "direction",
            "interval_position",
            "observed_pattern"
        ]
    ).size().reset_index(name="case_count")

    print("GD6 cases:", len(cases))

    print(
        cases.groupby(
            ["target","interval_position"]
        ).size().to_string()
    )

    print("\n===== GD6 ERROR SUMMARY =====")

    print(error_summary.to_string(index=False))

    # ======================================================
    return cases, redacted, error_summary

def render_report(error_summary):

    # GD6 MARKDOWN REPORT

    lines = [
        "# GD6 - Analysis of 20 actual validation errors",
        "",
        "Ten large absolute errors per gross-flow target;",
        "distinct account/origin pairs preferred.",
        "",
        "Real validation errors selected diagnostically, "
        "not a representative random sample.",
        "",
        "Detailed monetary amounts, dates and account IDs "
        "stay outside LTW in error_cases_real_private.csv.",
        "",
        "Observed patterns are not established causal explanations.",
        "Original AR/AP, balance and five hard-case "
        "requirements remain unverified.",
        "",
        "| Target | Direction | Interval position | Observable pattern | Cases |",
        "|---|---|---|---|---:|"
    ]

    for r in error_summary.itertuples():

        lines.append(
            f"| {r.target} | {r.direction} | "
            f"{r.interval_position} | {r.observed_pattern} | "
            f"{r.case_count} |"
        )

    lines += [
        "",
        "Review source completeness, past-only history, "
        "extreme value effects and historical AR/AP if approved.",
        "",
        "Do not tune on the reserved final test.",
        "No rows imputed or fabricated."
    ]
    return "\n".join(lines)+"\n"

