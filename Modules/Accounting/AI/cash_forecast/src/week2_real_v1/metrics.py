import numpy as np


def wape(y,p):

    y,p = np.asarray(y,float),np.asarray(p,float)

    denom = np.abs(y).sum()

    return (
        float(np.abs(y-p).sum()/denom)
        if len(y) and denom > 0
        else None
    )


def mase(errors,scales):

    values = [
        float(e)/s
        for e,s in zip(errors,scales)
        if s is not None and s > 0
    ]

    return (
        (float(np.mean(values)),len(values))
        if values
        else (None,0)
    )


def quantile_metrics(y,p):

    y,p = np.asarray(y,float),np.asarray(p,float)

    if not len(y) or p.shape != (len(y),3):
        raise ValueError("Invalid quantile arrays")

    q = np.array([.1,.5,.9])
    err = y[:,None]-p

    return dict(
        wape=wape(y,p[:,1]),
        pinball=np.maximum(
            q*err,
            (q-1)*err
        ).mean(axis=0).tolist(),
        coverage=float(
            np.mean(
                (p[:,0]<=y)&(y<=p[:,2])
            )
        ),
        width=float(
            np.mean(p[:,2]-p[:,0])
        )
    )
