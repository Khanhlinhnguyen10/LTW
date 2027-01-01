import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2])
)

from src.week2_real_v1.common import *

from collections import Counter
import numpy as np

from src.week2_real_v1.baseline_b1 import (
    actual_path,
    predict_path,
    sums,
    train_scale,
    train_residuals
)

from src.week2_real_v1.baseline_b2 import due_schedule
from src.week2_real_v1.metrics import wape,mase


def main():

    series,folds,cap,selection,design = load_weekly()

    previous = {
        (
            r["fold_id"],
            int(r["horizon_weeks"])
        ):
        int(r["complete_cashflow_windows"])
        for r in read_csv(
            "docs/horizon_eligibility_summary.csv"
        )
        if r["role"]=="EVALUATION"
        and r["fold_id"]!="FINAL_TEST"
    }

    readiness,results,predictions = [],[],[]

    for fid,tr,vs,ve in folds:

        for h in (4,8,12):

            count = Counter()
            groups = [[],[]]

            for a,weeks in series.items():

                scales = [
                    train_scale(weeks,tr,h,j)
                    for j in range(2)
                ]

                residuals = train_residuals(
                    weeks,tr,h
                )

                start = vs

                while start+(h-1)*W+D6 <= ve:

                    count["possible"] += 1

                    actual = actual_path(
                        weeks,start,h
                    )

                    if actual is not None:

                        count["target_ok"] += 1

                        method,path = predict_path(
                            weeks,start,h
                        )

                        count[method] += 1

                        if path is not None:

                            y,p = sums(actual),sums(path)

                            for j in range(2):

                                res = residuals.get(
                                    (method,j),[]
                                )

                                lo = hi = None

                                if len(res)>=20:

                                    q = np.quantile(
                                        res,[.1,.9]
                                    )

                                    lo = max(
                                        0,
                                        min(
                                            p[j],
                                            p[j]+float(q[0])
                                        )
                                    )

                                    hi = max(
                                        p[j],
                                        p[j]+float(q[1])
                                    )

                                groups[j].append((
                                    y[j],
                                    p[j],
                                    scales[j],
                                    lo,
                                    hi
                                ))

                                predictions.append((
                                    fid,
                                    a,
                                    start-timedelta(days=1),
                                    h,
                                    TARGETS[j],
                                    method,
                                    y[j],
                                    p[j],
                                    lo,
                                    hi,
                                    len(res)
                                ))

                    start += W

            need(
                count["target_ok"] == previous[fid,h],
                "Week 1 horizon coverage mismatch"
            )

            readiness.append((
                fid,h,
                *[
                    count[k]
                    for k in (
                        "possible",
                        "target_ok",
                        "P52",
                        "P4",
                        "NO_REFERENCE"
                    )
                ]
            ))

            for target,rows in zip(TARGETS,groups):

                y = [r[0] for r in rows]
                p = [r[1] for r in rows]

                m,nm = mase(
                    [
                        abs(x-z)
                        for x,z in zip(y,p)
                    ],
                    [r[2] for r in rows]
                )

                intervals = [
                    r for r in rows
                    if r[3] is not None
                ]

                cov = (
                    np.mean([
                        r[3]<=r[0]<=r[4]
                        for r in intervals
                    ])
                    if intervals else None
                )

                width = (
                    np.mean([
                        r[4]-r[3]
                        for r in intervals
                    ])
                    if intervals else None
                )

                results.append((
                    fid,h,target,"B1",
                    "REAL_VALIDATION_PILOT_NOT_OFFICIAL",
                    len(rows),
                    wape(y,p),
                    m,nm,
                    len(intervals),
                    cov,width
                ))

                results.append((
                    fid,h,target,"B2",
                    "BLOCKED_HISTORICAL_AR_AP",
                    0,None,None,0,0,None,None
                ))

    table(
        O/"baseline_readiness.csv",
        [
            "fold","horizon","possible",
            "target_ok","ref52","ref4","no_ref"
        ],
        readiness
    )

    table(
        O/"baseline_results.csv",
        [
            "fold","horizon","target",
            "baseline","status","n_scored",
            "wape","mase","n_mase","n_interval",
            "coverage80","interval_width"
        ],
        results
    )

    table(
        D/"b1_validation_predictions.csv",
        [
            "fold",
            "account_id",
            "origin_week_end",
            "horizon",
            "target",
            "reference",
            "actual",
            "p50",
            "p10",
            "p90",
            "train_residual_count"
        ],
        predictions
    )

    blocked = due_schedule(
        None,None,None,None,False,None,None,False
    )

    need(
        blocked["prediction"] is None,
        "B2 did not abstain"
    )

    txt(
        M/"GD2_BASELINES.md",
        "# GD2 - Real-data baseline diagnostic\n\n"
        "B1 uses real Berka validation windows, "
        "cumulative 4/8/12-week flows, seasonal 52-week "
        "or recursive 4-week references. "
        "MASE uses per-account, horizon-specific "
        "cumulative train-only scale; undefined scales "
        "are omitted with counts. "
        "P10/P90 use method-specific training residual quantiles, "
        "only when at least 20 residuals exist "
        "(unapproved pilot rule). "
        "These are descriptive pilot scores, not formal acceptance. "
        "B2 abstains: historical linked AR/AP "
        "and settlement snapshots missing. "
        "No strongest baseline or final-test score. "
        "No cross-dataset merge.\n"
    )

    print(
        "GD2 REAL B1 PILOT PASS; B2 BLOCKED; "
        "official comparison NOT EXECUTED",
        flush=True
    )

if __name__=="__main__":
    main()
