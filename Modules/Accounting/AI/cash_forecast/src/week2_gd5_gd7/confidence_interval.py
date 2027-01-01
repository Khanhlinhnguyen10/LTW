import numpy as np
import pandas as pd
from .common import N, BLOCKS, BOOT_SEED, GROSS, MAIN, B1, B2, ABL1, NET, ABL2, need, fmt

def calculate_intervals(ctx):
    meta, n, accounts, ai, week, folds, pred = ctx.meta, ctx.n, ctx.accounts, ctx.ai, ctx.week, ctx.folds, ctx.pred
    print("\n===== GD5 - CONFIDENCE INTERVAL 95% =====")


    def div(a, b):

        a, b = np.broadcast_arrays(
            np.asarray(a, float),
            np.asarray(b, float)
        )

        return np.divide(
            a,
            b,
            out=np.full(a.shape, np.nan),
            where=b > 0
        )


    pairs = [
        (t, r, MAIN, "BASELINE")
        for t in GROSS
        for r in (B1, B2)
    ]

    pairs += [
        (t, ABL1, MAIN, "REMOVE_ROLLING")
        for t in GROSS
    ]

    pairs += [
        ("y_net", NET, ABL2, "DIRECT_NET_POINT")
    ]

    ci = []

    for length in BLOCKS:

        rng = np.random.default_rng(
            BOOT_SEED + length
        )

        # Resample account proxies globally.
        A = rng.multinomial(
            len(accounts),
            np.full(len(accounts), 1/len(accounts)),
            size=N
        )

        W = A[:, ai].astype(float)

        block = week // length

        # Same time-block multiplicities for every model.
        for fold in folds:

            ix = np.flatnonzero(
                meta.fold.to_numpy() == fold
            )

            nb = 12 // length

            T = rng.multinomial(
                nb,
                np.full(nb, 1/nb),
                size=N
            )

            W[:, ix] *= T[:, block[ix]]

        block_keys = np.array([
            f"{f}:{b}"
            for f, b in zip(meta.fold, block)
        ])

        slices = {
            "ALL_WEEKLY_STEPS": np.ones(n, bool)
        }

        slices.update({
            f"WEEKLY_STEP_{h}": meta.step.to_numpy() == h
            for h in (4, 8, 12)
        })

        def emit(
            scope,
            target,
            reference,
            candidate,
            metric,
            unit,
            point,
            reps,
            mask
        ):

            k = int(mask.sum())

            ac = len(set(
                meta.account_id.to_numpy()[mask]
            ))

            nb = len(set(block_keys[mask]))

            finite = reps[np.isfinite(reps)]

            enough = (
                k >= 20 and ac >= 3 and nb >= 2
            )

            status = (
                "EXPLORATORY_CI"
                if enough and len(finite) >= int(.9*N)
                else (
                    "NOT_EVALUABLE_SPARSE"
                    if not enough
                    else "UNSTABLE_REPLICATES"
                )
            )

            lo, hi = (
                np.quantile(finite, [.025, .975])
                if status == "EXPLORATORY_CI"
                else (np.nan, np.nan)
            )

            ci.append(dict(
                scope=scope,
                block_weeks=length,
                target=target,
                reference=reference,
                candidate=candidate,
                metric=metric,
                unit=unit,
                n_rows=k,
                n_account_proxies=ac,
                n_occupied_fold_blocks=nb,
                valid_replicates=len(finite),
                requested_replicates=N,
                estimate=float(point),
                ci95_low=lo,
                ci95_high=hi,
                status=status
            ))

        for scope, mask in slices.items():

            if not mask.any():
                continue

            Z = W[:, mask]

            # Paired comparison: baseline and ablation.
            for target, reference, candidate, experiment in pairs:

                y = meta[target].to_numpy()[mask]

                a = np.abs(
                    y-pred[reference,target].p50.to_numpy()[mask]
                )

                b = np.abs(
                    y-pred[candidate,target].p50.to_numpy()[mask]
                )

                aa = Z @ a
                bb = Z @ b

                denom = Z @ np.abs(y)

                d0 = np.abs(y).sum()

                for metric, unit, point, reps in [

                    (
                        "WAPE_REDUCTION",
                        "percentage_points",
                        100*div(a.sum()-b.sum(), d0),
                        100*div(aa-bb, denom)
                    ),

                    (
                        "RELATIVE_WAPE_IMPROVEMENT",
                        "percent",
                        100*div(a.sum()-b.sum(), a.sum()),
                        100*div(aa-bb, aa)
                    )
                ]:

                    emit(
                        scope, target,
                        reference, candidate,
                        metric, unit,
                        point, reps, mask
                    )

            # Confidence intervals for model WAPE and coverage.
            for (method, target), g in pred.items():

                y = meta[target].to_numpy()[mask]

                err = np.abs(
                    y-g.p50.to_numpy()[mask]
                )

                emit(
                    scope,
                    target,
                    "",
                    method,
                    "WAPE",
                    "percent",
                    100*div(err.sum(), np.abs(y).sum()),
                    100*div(Z@err, Z@np.abs(y)),
                    mask
                )

                if method not in (MAIN, ABL1):
                    continue

                valid = (
                    mask
                    & g[["p10","p90"]].notna().all(axis=1).to_numpy()
                )

                hit = (
                    (g.actual >= g.p10)
                    & (g.actual <= g.p90)
                ).to_numpy()[valid].astype(float)

                ZZ = W[:, valid]

                emit(
                    scope,
                    target,
                    "",
                    method,
                    "COVERAGE80",
                    "percent",
                    100*div(hit.sum(), len(hit)),
                    100*div(ZZ@hit, ZZ.sum(axis=1)),
                    valid
                )

        print(
            "GD5 bootstrap completed: block weeks",
            length
        )

    ci = pd.DataFrame(ci)

    if not (ci.status == "EXPLORATORY_CI").any():
        print("WARNING: No adequately supported CI.")

    summary = ci[
        (ci.block_weeks == 4)
        & (ci.scope == "ALL_WEEKLY_STEPS")
        & (ci.metric == "RELATIVE_WAPE_IMPROVEMENT")
    ]

    print(
        summary[
            [
                "target",
                "reference",
                "candidate",
                "estimate",
                "ci95_low",
                "ci95_high",
                "status"
            ]
        ].round(3).to_string(index=False)
    )

    # ======================================================
    return ci, summary

def render_report(summary):

    # GD5 MARKDOWN REPORT

    lines = [
        "# GD5 - Exploratory 95% confidence intervals",
        "",
        "Paired account-proxy and origin-time-block bootstrap;",
        "2,000 replicates per block length.",
        "",
        "Resample eligible account proxies globally and "
        "non-overlapping 4-week blocks within each fixed "
        "validation fold; 6-week sensitivity.",
        "",
        "One model seed only because all three matched exactly.",
        "Percentile interval: 2.5% and 97.5%.",
        "",
        "No final test, no refitting; fixed validation-selected baseline.",
        "No independence or formal coverage guarantee.",
        "",
        "Draft R21 block policy remains unapproved.",
        "Overlapping horizons and three imbalanced folds limit inference.",
        "",
        "Sparse or unstable slices abstain.",
        "20 rows, 3 proxies, 2 occupied blocks and 90% valid "
        "draws are local diagnostic rules.",
        "",
        "| Target | Reference | Candidate | Relative WAPE improvement % | 95% interval | Status |",
        "|---|---|---|---:|---|---|"
    ]

    for r in summary.itertuples():

        lines.append(
            f"| {r.target} | {r.reference} | {r.candidate} | "
            f"{fmt(r.estimate)} | "
            f"[{fmt(r.ci95_low)}, {fmt(r.ci95_high)}] | "
            f"{r.status} |"
        )

    lines += [
        "",
        "Intervals describe fixed-model validation performance, "
        "not a formal G1 or deployment decision.",
        "",
        "P10-P90 are 80% prediction intervals, "
        "not 95% confidence intervals.",
        "Weekly steps 4/8/12 are not cumulative horizons."
    ]
    return "\n".join(lines)+"\n"

