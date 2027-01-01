import numpy as np

from .common import need
from .quantile_model import fit_quantiles
from .metrics import quantile_metrics, mase


def feature_sets(registry, spec):

    removed = set(
        spec["methods"]["ABL1"]["removed_feature_groups"]
    )

    full = [
        r["feature_name"]
        for r in registry
    ]

    reduced = [
        r["feature_name"]
        for r in registry
        if r["feature_group"] not in removed
    ]

    need(
        len(set(full))==len(full)==110
        and len(reduced)==75
        and len(set(full)-set(reduced))==35,
        "Week1 feature specification changed"
    )

    return full,reduced


def formal_guard(design,spec,Xtr,Xv,cols):

    need(
        design["training_authorized"] is True
        and design["g0_status"]=="APPROVED"
        and design["g1_status"]=="APPROVED"
        and spec["training_authorized"] is True
        and design["features"]["approved_features"]==110,
        "Formal training NOT authorized"
    )

    need(
        len(cols)==110
        and set(cols)==set(Xtr.columns)==set(Xv.columns),
        "Approved full feature matrix required"
    )

    need(
        Xtr.index.is_unique
        and Xv.index.is_unique
        and set(Xtr.index).isdisjoint(set(Xv.index)),
        "Unique disjoint sample IDs required"
    )


def score_pair(actual,main,ablation,train_scales):

    y = np.asarray(actual,float)

    need(
        len(y)==len(main)==len(ablation)==len(train_scales),
        "Common sample mismatch"
    )

    scores = {}

    for name,p in (
        ("MAIN",main),
        ("ABLATION",ablation)
    ):

        p = np.asarray(p,float)

        need(
            p.shape==(len(y),3)
            and np.isfinite(p).all()
            and np.isfinite(y).all()
            and (np.diff(p,axis=1)>=0).all(),
            "Invalid predictions"
        )

        scores[name] = quantile_metrics(y,p)

        m,n = mase(
            np.abs(y-p[:,1]),
            train_scales
        )

        scores[name].update(
            mase=m,
            n_mase=n,
            n_scored=len(y)
        )

    b = scores["MAIN"]["wape"]
    a = scores["ABLATION"]["wape"]

    scores["relative_wape_degradation"] = (
        (a-b)/b
        if b is not None and a is not None and b>0
        else None
    )

    return scores


# ==========================================
# ABL1 - REMOVE AR/AP FEATURES
# ==========================================

def run_abl1(
    design,spec,registry,
    Xtr,Xv,ytr,yv,
    train_scales,
    seed,params,rounds
):

    full,reduced = feature_sets(registry,spec)

    formal_guard(
        design,spec,Xtr,Xv,full
    )

    need(
        Xtr.index.equals(ytr.index)
        and Xv.index.equals(yv.index),
        "Target identity mismatch"
    )

    output = {}

    for target in ("y_inflow","y_outflow"):

        p,_,_ = fit_quantiles(
            Xtr[full],
            ytr[target],
            Xv[full],
            seed,
            params,
            rounds
        )

        q,_,_ = fit_quantiles(
            Xtr[reduced],
            ytr[target],
            Xv[reduced],
            seed,
            params,
            rounds
        )

        output[target] = score_pair(
            yv[target],
            p,
            q,
            train_scales[target]
        )

    return output


# ==========================================
# ABL2 - SIGNED NET CASHFLOW QUANTILES
# ==========================================

def fit_signed_net(
    Xtr,ytr,Xv,
    seed,params,rounds
):

    import lightgbm as lgb

    need(
        seed in (42,102,2026),
        "Unexpected seed"
    )

    out = []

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
            device_type="cpu",
            num_threads=1,
            verbosity=-1
        )

        model = lgb.train(
            p,
            lgb.Dataset(Xtr,label=ytr),
            num_boost_round=rounds
        )

        out.append(
            model.predict(Xv,num_threads=1)
        )

    raw = np.column_stack(out)

    need(
        np.isfinite(raw).all(),
        "Nonfinite signed forecasts"
    )

    # Negative net cashflows are valid.
    # Do not clip signed targets or predictions at zero.

    return np.sort(raw,axis=1)


def run_abl2(
    design,spec,registry,
    Xtr,Xv,ytr,yv,
    main_net,
    train_scales,
    seed,params,rounds
):

    full,_ = feature_sets(registry,spec)

    formal_guard(
        design,spec,Xtr,Xv,full
    )

    need(
        design["forecast"]["joint_uncertainty_method_approved"] is True,
        "Approved coherent MAIN net distribution required"
    )

    need(
        Xtr.index.equals(ytr.index)
        and Xv.index.equals(yv.index)
        and Xv.index.equals(main_net.index),
        "Common sample identity mismatch"
    )

    # main_net must be produced by the approved
    # joint uncertainty pipeline.
    # Do not subtract marginal P10/P50/P90 directly.

    direct = fit_signed_net(
        Xtr[full],
        ytr["y_net"],
        Xv[full],
        seed,
        params,
        rounds
    )

    return score_pair(
        yv["y_net"],
        main_net[["p10","p50","p90"]].to_numpy(),
        direct,
        train_scales
    )
