import statistics
from datetime import timedelta
from .common import W, flow


def history_features(weeks, origin):

    f = {}

    for w in (4,8,13,26):

        hist = [
            weeks.get(origin-i*W)
            for i in range(w)
        ]

        f[f"missing_ratio_{w:02d}"] = (
            sum(not r[0] for r in hist)/w
            if all(r is not None for r in hist)
            else None
        )

    for j,name in enumerate(("inflow","outflow")):

        for lag in (1,2,4,8,13,26,52):

            v = flow(
                weeks,
                origin-(lag-1)*W
            )

            f[f"{name}_lag_{lag:02d}"] = (
                float(v[j]) if v is not None else None
            )

        for w in (4,8,13,26):

            vals = [
                flow(weeks,origin-i*W)
                for i in range(w)
            ]

            stats = [None]*6

            if all(v is not None for v in vals):

                x = [
                    float(v[j])
                    for v in vals
                ]

                stats = [
                    statistics.mean(x),
                    statistics.pstdev(x),
                    statistics.median(x),
                    min(x),
                    max(x),
                    sum(z == 0 for z in x)/w
                ]

            for key,val in zip(
                (
                    "mean",
                    "std",
                    "median",
                    "min",
                    "max",
                    "zero_ratio"
                ),
                stats
            ):

                f[f"{name}_rolling_{key}_{w:02d}"] = val

    return f


def calendar_features(target):

    days = [
        target+timedelta(days=i)
        for i in range(7)
    ]

    ends = [
        d for d in days
        if (d+timedelta(days=1)).month != d.month
    ]

    return dict(
        calendar_week_of_year=target.isocalendar().week,
        calendar_month=target.month,
        calendar_quarter=(target.month-1)//3+1,
        calendar_is_month_end_week=int(bool(ends)),
        calendar_is_quarter_end_week=int(
            any(d.month in (3,6,9,12) for d in ends)
        ),
        calendar_is_year_end_week=int(
            any(d.month == 12 for d in ends)
        )
    )
