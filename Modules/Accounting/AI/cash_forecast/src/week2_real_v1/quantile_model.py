import numpy as np
from .common import need


def fit_quantiles(Xtr,ytr,Xv,seed,params,rounds):

    import lightgbm as lgb

    need(
        seed in (42,102,2026),
        "Unexpected seed"
    )

    need(
        len(Xtr) == len(ytr)
        and len(Xtr) > 0
        and len(Xv) > 0,
        "Empty training or evaluation arrays"
    )

    out,models = [],[]

    for alpha in (.1,.5,.9):

        p = dict(
            params,
            objective="quantile",
            metric="quantile",
            alpha=alpha,
            seed=seed,
            feature_fraction_seed=seed,
            bagging_seed=seed,
            data_random_seed=seed,
            deterministic=True,
            force_col_wise=True,
            num_threads=1,
            verbosity=-1,
            device_type="cpu"
        )

        model = lgb.train(
            p,
            lgb.Dataset(Xtr,label=ytr),
            num_boost_round=rounds
        )

        out.append(
            model.predict(Xv,num_threads=1)
        )

        models.append(model)

    raw = np.column_stack(out)

    need(
        np.isfinite(raw).all(),
        "Nonfinite predictions"
    )

    fixed = np.sort(
        np.maximum(raw,0),
        axis=1
    )

    crossing = int(
        np.any(
            np.diff(raw,axis=1)<0,
            axis=1
        ).sum()
    )

    return fixed,models,crossing
