from .common import W, D6, flow


def actual_path(weeks,start,h):

    a = [
        flow(weeks,start+i*W)
        for i in range(h)
    ]

    return (
        a if all(v is not None for v in a)
        else None
    )


def predict_path(weeks,start,h):

    if not 1 <= h <= 12:
        raise ValueError("Invalid horizon")

    p = actual_path(
        weeks,
        start-52*W,
        h
    )

    if p is not None:
        return "P52",p

    p = actual_path(
        weeks,
        start-4*W,
        4
    )

    if p is not None:
        return "P4",[p[i%4] for i in range(h)]

    return "NO_REFERENCE",None


def sums(path):

    return tuple(
        float(sum(v[j] for v in path))
        for j in range(2)
    )


def train_residuals(weeks,train_end,h):

    residuals = {}

    for start in sorted(weeks):

        if start+(h-1)*W+D6 > train_end:
            break

        a = actual_path(weeks,start,h)
        method,p = predict_path(weeks,start,h)

        if a is not None and p is not None:

            y,z = sums(a),sums(p)

            for j in range(2):

                residuals.setdefault(
                    (method,j),[]
                ).append(y[j]-z[j])

    return residuals


def train_scale(weeks,train_end,h,j):

    for lag in (52,4):

        errors = []

        for start in sorted(weeks):

            if start+(h-1)*W+D6 > train_end:
                break

            a = actual_path(weeks,start,h)

            b = actual_path(
                weeks,
                start-lag*W,
                h
            )

            if a is not None and b is not None:

                errors.append(
                    abs(sums(a)[j]-sums(b)[j])
                )

        if errors:

            scale = sum(errors)/len(errors)

            return scale if scale > 0 else None

    return None
