import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2])
)

from src.week2_real_v1.common import *

import pandas as pd

from src.week2_real_v1.quantile_model import fit_quantiles
from src.week2_real_v1.metrics import quantile_metrics


def main():

    design = read_json(
        "configs/experiment_design.json"
    )

    search = read_json(
        "configs/model_search_space.json"
    )

    draft = read_json(
        f"configs/{V}/split_manifest_draft.json"
    )

    need(
        all(
            sha(D/p)==h
            for p,h in draft["output_sha256"].items()
        ),
        "GD1 matrix hash mismatch"
    )

    features = pd.read_csv(D/"features.csv")
    labels = pd.read_csv(D/"weekly_targets.csv")
    membership = pd.read_csv(D/"split_membership.csv")

    need(
        features.sample_id.is_unique
        and labels.sample_id.is_unique,
        "Duplicate sample ID"
    )

    data = membership.merge(
        labels,
        on="sample_id",
        validate="many_to_one"
    ).merge(
        features,
        on="sample_id",
        validate="many_to_one"
    )

    need(
        len(data)==len(membership),
        "Unmatched sample"
    )

    names = draft["feature_columns"]

    need(
        len(names)==72
        and set(names)<=set(data.columns),
        "Unexpected pilot matrix"
    )

    for k in (
        "history12_complete",
        "target_usable",
        "origin_usable"
    ):

        if data[k].dtype != bool:
            data[k] = data[k].map(flag)

    need(
        not data.duplicated(
            ["fold","role","sample_id"]
        ).any(),
        "Duplicate fold member"
    )

    ready = []

    for fid in sorted(data.fold.unique()):

        for step in range(1,13):

            sub = data[
                (data.fold==fid)
                & (data.step==step)
            ]

            train = sub[sub.role=="TRAIN"]
            val = sub[sub.role=="VALIDATION"]

            need(
                set(train.sample_id).isdisjoint(
                    val.sample_id
                ),
                "Train/val overlap"
            )

            def usable(frame):

                return frame[
                    frame.history12_complete
                    & frame.target_usable
                    & frame.origin_usable
                ]

            a,b = usable(train),usable(val)

            ready.append((
                fid,
                step,
                len(train),
                len(val),
                len(a),
                len(b),
                int(a[names].isna().sum().sum()),
                int(b[names].isna().sum().sum())
            ))

    table(
        O/"quantile_readiness.csv",
        [
            "fold","step",
            "train_all","val_all",
            "train_conditional","val_conditional",
            "train_missing_cells","val_missing_cells"
        ],
        ready
    )

    params = {
        "learning_rate":.05,
        "num_leaves":15,
        "max_depth":5,
        "min_data_in_leaf":10,
        "lambda_l1":0,
        "lambda_l2":0
    }

    seeds = search["proposed_seeds"]

    need(
        seeds==[42,102,2026],
        "Seed config mismatch"
    )

    js(
        C/"training_config.json",
        {
            "scope":"DRAFT_REAL_DATA_TRAINING_PLAN",
            "training_executed":False,
            "seeds":seeds,
            "quantiles":[.1,.5,.9],
            "steps":list(range(1,13)),
            "params":params,
            "num_boost_round":100,
            "tuned":False,
            "candidate_model_count":648,
            "checkpoint_saved":False,
            "g0":design["g0_status"],
            "g1":design["g1_status"],
            "blockers":[
                "G0/G1 approval",
                "approved 110-feature matrix",
                "verified historical AR/AP and balance"
            ]
        }
    )

    table(
        O/"quantile_results.csv",
        [
            "fold","seed","step","target",
            "status","wape",
            "pinball_p10","pinball_p50","pinball_p90",
            "coverage80","checkpoint_sha256"
        ],
        [
            (
                fid,seed,h,target,
                "BLOCKED_NOT_TRAINED",
                None,None,None,None,None,None
            )
            for fid in sorted(data.fold.unique())
            for seed in seeds
            for h in range(1,13)
            for target in TARGETS
        ]
    )

    txt(
        M/"GD3_QUANTILE.md",
        "# GD3 - Real data training readiness\n\n"
        "The actual GD1 feature, label and split matrices "
        "were loaded, joined, hash-verified and audited. "
        "No synthetic AR/AP, no holdout scoring, no fitted model. "
        "The LightGBM quantile trainer is implemented, "
        "but official fitting is blocked by G0/G1 "
        "and the missing 38 features. "
        "The 648 candidate model fits are planned, not executed. "
        "No checkpoint or model SHA256 exists. "
        "See quantile_readiness.csv, quantile_results.csv "
        "and training_config.json.\n"
    )

    print(
        "GD3 REAL MATRIX READY; TRAINING BLOCKED; "
        "CHECKPOINT NOT SAVED",
        flush=True
    )

if __name__=="__main__":
    main()
