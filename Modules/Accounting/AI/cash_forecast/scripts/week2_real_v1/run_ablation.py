import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2])
)

import numpy as np
import pandas as pd

from src.week2_real_v1.common import *
from src.week2_real_v1.ablation import feature_sets


def main():

    spec = read_json(
        "configs/baseline_ablation_spec.json"
    )

    design = read_json(
        "configs/experiment_design.json"
    )

    temporal = read_json(
        "configs/temporal_split_spec.json"
    )

    split = read_json(
        f"configs/{V}/split_manifest_draft.json"
    )

    training = read_json(
        f"configs/{V}/training_config.json"
    )

    registry = read_csv(
        "docs/feature_registry.csv"
    )

    full,reduced = feature_sets(
        registry,spec
    )

    names = split["feature_columns"]

    need(
        len(set(names))==72
        and set(names)<=set(reduced),
        "Unexpected pilot feature matrix"
    )

    missing_main = set(full)-set(names)
    missing_reduced = set(reduced)-set(names)

    need(
        len(missing_main)==38
        and len(missing_reduced)==3,
        "Review missing feature groups"
    )

    # ======================================
    # VERIFY MATRIX INTEGRITY
    # ======================================

    need(
        all(
            sha(D/p)==h
            for p,h in split["output_sha256"].items()
        ),
        "GD1 matrix changed"
    )

    f = pd.read_csv(D/"features.csv")
    y = pd.read_csv(D/"weekly_targets.csv")
    m = pd.read_csv(D/"split_membership.csv")

    need(
        f.sample_id.is_unique
        and y.sample_id.is_unique,
        "Duplicate sample ID"
    )

    need(
        set(f.columns)==set(names)|{"sample_id"},
        "Feature schema changed"
    )

    data = m.merge(
        y,
        on="sample_id",
        validate="many_to_one"
    ).merge(
        f,
        on="sample_id",
        validate="many_to_one"
    )

    need(
        len(data)==len(m)
        and not data.duplicated(
            ["fold","role","sample_id"]
        ).any(),
        "Invalid membership"
    )

    for k in (
        "history12_complete",
        "origin_usable",
        "target_usable",
        "path_complete"
    ):

        if data[k].dtype!=bool:
            data[k]=data[k].map(flag)

    date0 = pd.to_datetime(data.origin_week_end)
    date1 = pd.to_datetime(data.target_week_end)

    need(
        (
            date1-date0
            == pd.to_timedelta(data.step*7,unit="D")
        ).all(),
        "Wrong horizon"
    )

    need(
        date1.max()<=pd.Timestamp(split["pretest_end"]),
        "Holdout overlap"
    )

    need(
        set(data.fold)=={"FOLD_1","FOLD_2","FOLD_3"},
        "Unexpected folds"
    )

    need(
        set(data.role)=={"TRAIN","VALIDATION"},
        "Unexpected roles"
    )

    # ======================================
    # VERIFY SIGNED NET TARGET
    # ======================================

    observed = data[data.target_usable]

    need(
        np.isfinite(
            observed[
                ["y_inflow","y_outflow","y_net"]
            ]
        ).all().all()
        and np.allclose(
            observed.y_inflow-observed.y_outflow,
            observed.y_net,
            atol=1e-8,
            rtol=1e-10
        ),
        "Signed net reconciliation failed"
    )

    # ======================================
    # VERIFY SAME TEMPORAL FOLDS
    # ======================================

    for fold in temporal["folds"]:

        if fold["evaluation_type"]!="VALIDATION":
            continue

        tr = data[
            (data.fold==fold["fold_id"])
            & (data.role=="TRAIN")
        ]

        va = data[
            (data.fold==fold["fold_id"])
            & (data.role=="VALIDATION")
        ]

        need(
            set(tr.sample_id).isdisjoint(va.sample_id),
            "Fold overlap"
        )

        need(
            (
                pd.to_datetime(tr.target_week_end)
                <= pd.Timestamp(fold["train_end"])
            ).all(),
            "Train boundary"
        )

        first = (
            pd.to_datetime(va.origin_week_end)
            + pd.Timedelta(days=1)
        )

        need(
            (first>=pd.Timestamp(fold["evaluation_start"])).all()
            and (
                pd.to_datetime(va.target_week_end)
                <= pd.Timestamp(fold["evaluation_end"])
            ).all(),
            "Validation boundary"
        )

    # ======================================
    # EXPORT ABLATION FEATURE GROUPS
    # ======================================

    groups = sorted({
        r["feature_group"]
        for r in registry
    })

    table(
        O/"ablation_feature_groups.csv",
        [
            "group",
            "MAIN_designed",
            "ABL1_designed",
            "pilot_available",
            "MAIN_missing",
            "ABL1_missing"
        ],
        [
            (
                g,

                sum(
                    r["feature_group"]==g
                    for r in registry
                ),

                sum(
                    r["feature_group"]==g
                    and r["feature_name"] in reduced
                    for r in registry
                ),

                sum(
                    r["feature_group"]==g
                    and r["feature_name"] in names
                    for r in registry
                ),

                sum(
                    r["feature_group"]==g
                    and r["feature_name"] in missing_main
                    for r in registry
                ),

                sum(
                    r["feature_group"]==g
                    and r["feature_name"] in missing_reduced
                    for r in registry
                )
            )
            for g in groups
        ]
    )

    # ======================================
    # REAL DATA COMMON SAMPLE READINESS
    # ======================================

    ready = []

    for fid in sorted(data.fold.unique()):

        for step in range(1,13):

            part = data[
                (data.fold==fid)
                & (data.step==step)
            ]

            tr = part[part.role=="TRAIN"]
            va = part[part.role=="VALIDATION"]

            def eligible(x):

                return x[
                    x.history12_complete
                    & x.origin_usable
                    & x.target_usable
                ]

            a,b = eligible(tr),eligible(va)

            ready.append((
                fid,
                step,
                len(tr),
                len(va),
                len(a),
                len(b),
                int(b.path_complete.sum()),
                0,
                "BLOCKED_MAIN"
            ))

    table(
        O/"ablation_readiness.csv",
        [
            "fold",
            "weekly_step",
            "train_total",
            "val_total",
            "pilot_train",
            "pilot_val",
            "pilot_val_complete_path",
            "official_common_scored",
            "comparison_status"
        ],
        ready
    )

    # ======================================
    # LOCK SAME CONFIGURATION AS GD3
    # ======================================

    need(
        training["seeds"]==[42,102,2026]
        and training["quantiles"]==[.1,.5,.9],
        "GD3 configuration mismatch"
    )

    js(
        C/"ablation_config.json",
        {
            "scope":"REAL_DATA_READINESS_ONLY",
            "main_features":full,
            "abl1_features":reduced,
            "pilot_features":names,
            "main_missing_features":sorted(missing_main),
            "abl1_missing_features":sorted(missing_reduced),
            "seeds":training["seeds"],
            "quantiles":training["quantiles"],
            "steps":training["steps"],
            "parameters":training["params"],
            "num_boost_round":training["num_boost_round"],
            "tuning_approved":False,
            "g0":design["g0_status"],
            "g1":design["g1_status"],
            "source_training_authorized":design["training_authorized"],
            "joint_uncertainty_method_approved":
                design["forecast"]["joint_uncertainty_method_approved"],
            "reference":"MAIN",
            "training_executed":False,
            "official_comparison":False,
            "final_test_evaluated":False,
            "comparison_rules":spec["comparison_rules"]
        }
    )

    # ======================================
    # EXPORT EXPERIMENT STATUS
    # ======================================

    note1 = "BLOCKED_FULL_MAIN_AND_AR_AP"
    note2 = "BLOCKED_FULL_MAIN_AND_JOINT_NET"

    planned = []

    for fid,step,*_ in ready:

        for seed in training["seeds"]:

            for method,targets,reason in (
                (
                    "ABL1",
                    ("inflow_actual","outflow_actual"),
                    note1
                ),
                (
                    "ABL2",
                    ("net_cashflow",),
                    note2
                )
            ):

                for target in targets:

                    planned.append((
                        fid,
                        seed,
                        step,
                        method,
                        target,
                        reason,
                        0,
                        None,
                        None,
                        None,
                        None,
                        None
                    ))

    table(
        O/"ablation_results.csv",
        [
            "fold",
            "seed",
            "weekly_step",
            "experiment",
            "target",
            "status",
            "n_common_scored",
            "main_wape",
            "ablation_wape",
            "main_mase",
            "ablation_mase",
            "relative_wape_degradation"
        ],
        planned
    )

    # ======================================
    # GENERATE GD4 MARKDOWN
    # ======================================

    val = {
        fid:sum(r[5] for r in ready if r[0]==fid)
        for fid in sorted(data.fold.unique())
    }

    txt(
        M/"GD4_ABLATION.md",

        "# GD4 - Ablation study readiness\n\n"

        "Real GD1-GD3 data; validation only. "
        "No fitted ablation models or scores.\n\n"

        "## ABL1 - Remove AR/AP\n"

        "MAIN has 110 designed features. "
        "Removing 35 AR/AP features leaves 75. "
        "Only 72 are conditionally available; "
        "the remaining 3 non-AR/AP features are missing. "
        "The AR/AP contribution cannot be measured "
        "without an approved full MAIN.\n\n"

        "## ABL2 - Direct signed net cashflow\n"

        "Real net labels were reconciled against "
        "inflow minus outflow. "
        "Signed net forecasts are not clipped at zero. "
        "Compare on the same approved feature set and origins; "
        "a coherent MAIN net distribution is required. "
        "Marginal quantile subtraction is invalid.\n\n"

        f"## Real pilot validation step rows\n{val}\n\n"

        f"Planned comparison groups: {len(planned)}; "
        "actual scored groups: 0. "
        "No final test, no fabricated AR/AP, "
        "no formal improvement or acceptance result. "
        "G0/G1, missing features and joint uncertainty "
        "remain blockers. "
        "Weekly step groups are not cumulative "
        "4/8/12-week results.\n"
    )

    # ======================================
    # DISPLAY GD4 RESULTS
    # ======================================

    print(
        "MAIN features:",len(full),
        "available:",len(names),
        "missing:",len(missing_main)
    )

    print(
        "ABL1 features:",len(reduced),
        "missing:",len(missing_reduced)
    )

    print("ABL2 signed net target reconciliation: PASS")

    print(
        "Pilot validation step rows:",
        val
    )

    print(
        "Planned weekly comparison groups:",
        len(planned)
    )

    print("Actual scored groups: 0")
    print("ABL1: BLOCKED_FULL_MAIN_AND_AR_AP")
    print("ABL2: BLOCKED_FULL_MAIN_AND_JOINT_NET")


if __name__=="__main__":
    main()
