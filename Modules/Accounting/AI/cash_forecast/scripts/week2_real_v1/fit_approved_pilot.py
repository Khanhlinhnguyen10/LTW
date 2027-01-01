import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2])
)

from src.week2_real_v1.common import *

import argparse
import pandas as pd

from src.week2_real_v1.quantile_model import fit_quantiles
from src.week2_real_v1.evaluate_quantile import evaluate_predictions


def main():

    parser = argparse.ArgumentParser(
        description="Real Berka pilot after separate written approval"
    )

    parser.add_argument(
        "--approval",
        required=True,
        type=Path
    )

    args = parser.parse_args()

    approval = json.loads(
        args.approval.read_text(
            encoding="utf-8-sig"
        )
    )

    draft = read_json(
        f"configs/{V}/data_manifest_draft.json"
    )

    split = read_json(
        f"configs/{V}/split_manifest_draft.json"
    )

    config = read_json(
        f"configs/{V}/training_config.json"
    )

    key = "data/processed/weekly_cashflow_candidates.csv"

    need(
        approval.get("scope")=="REAL_BERKA_72_FEATURE_PILOT"
        and approval.get("license_cleared") is True
        and approval.get("point_in_time_limitation_accepted") is True
        and approval.get("history12_rule_approved") is True
        and approval.get("approved_by")
        and approval.get("approval_reference")
        and approval.get("weekly_sha256")==draft["input_sha256"][key],
        "Written pilot approval for this exact data version required"
    )

    need(
        sha(R/key)==draft["input_sha256"][key],
        "Dataset changed"
    )

    need(
        all(
            sha(D/p)==h
            for p,h in split["output_sha256"].items()
        ),
        "Matrix changed"
    )

    need(
        all(
            sha(R/p)==h
            for p,h in draft["input_sha256"].items()
        ),
        "Original input changed"
    )

    features = pd.read_csv(D/"features.csv")
    labels = pd.read_csv(D/"weekly_targets.csv")
    members = pd.read_csv(D/"split_membership.csv")

    data = members.merge(
        labels,
        on="sample_id",
        validate="many_to_one"
    ).merge(
        features,
        on="sample_id",
        validate="many_to_one"
    )

    need(
        len(data)==len(members),
        "Unmatched sample"
    )

    names = split["feature_columns"]

    need(
        len(names)==72
        and str(data.target_week_end.max())<=split["pretest_end"],
        "Wrong pilot matrix"
    )

    for k in (
        "history12_complete",
        "target_usable",
        "origin_usable"
    ):

        if data[k].dtype != bool:
            data[k] = data[k].map(flag)

    data = data[
        data.history12_complete
        & data.target_usable
        & data.origin_usable
    ]

    art = R/"artifacts"/V/"approved_pilot"
    local = D/"approved_pilot"
    report = O/"approved_pilot"

    for p in (art,local,report):

        need(
            not p.exists(),
            "Refusing to overwrite prior pilot: "+str(p)
        )

    for p in (art,local,report):
        p.mkdir(parents=True)

    scores = []
    hashes = []
    predictions = []

    for fid in ("FOLD_1","FOLD_2","FOLD_3"):

        for seed in config["seeds"]:

            for h in config["steps"]:

                part = data[
                    (data.fold==fid)
                    & (data.step==h)
                ]

                tr = part[part.role=="TRAIN"]
                va = part[part.role=="VALIDATION"]

                need(
                    set(tr.sample_id).isdisjoint(
                        va.sample_id
                    ),
                    "Train/validation overlap"
                )

                for target in ("y_inflow","y_outflow"):

                    if len(tr)<20 or len(va)==0:

                        scores.append((
                            fid,seed,h,target,
                            "ABSTAIN_INSUFFICIENT_DATA",
                            len(tr),len(va),
                            None,None,None,None,None,None,None
                        ))

                        continue

                    pred,models,cross = fit_quantiles(
                        tr[names],
                        tr[target],
                        va[names],
                        seed,
                        config["params"],
                        config["num_boost_round"]
                    )

                    metric = evaluate_predictions(
                        va[target],
                        pred
                    )

                    for q,model in zip(
                        (10,50,90),models
                    ):

                        name = f"{fid}_{seed}_{h:02d}_{target}_p{q}.txt"

                        path = art/name

                        model.save_model(str(path))

                        hashes.append(
                            (name,sha(path))
                        )

                    for sample,actual,row in zip(
                        va.sample_id,
                        va[target],
                        pred
                    ):

                        predictions.append((
                            fid,seed,h,target,
                            sample,actual,*row
                        ))

                    scores.append((
                        fid,seed,h,target,
                        "PILOT_FITTED",
                        len(tr),len(va),
                        metric["wape"],
                        *metric["pinball"],
                        metric["coverage"],
                        metric["width"],
                        cross
                    ))

            print(
                "Completed real pilot",
                fid,
                seed,
                flush=True
            )

    table(
        local/"predictions.csv",
        [
            "fold","seed","step","target",
            "sample_id","actual","p10","p50","p90"
        ],
        predictions
    )

    table(
        report/"metrics.csv",
        [
            "fold","seed","step","target","status",
            "n_train","n_val","wape",
            "pinball_p10","pinball_p50","pinball_p90",
            "coverage80","interval_width","crossing_before_repair"
        ],
        scores
    )

    table(
        report/"checkpoint_hashes.csv",
        ["filename","sha256"],
        hashes
    )

    txt(
        report/"README.md",
        "# Approved real-data pilot only\n\n"
        "This is not the official 110-feature MAIN model. "
        "Validation only, no final test or baseline ranking. "
        "The training threshold of 20 rows "
        "is a pilot engineering choice. "
        "Checkpoint hashes refer to actual pilot models.\n"
    )

    need(
        all(
            sha(art/name)==h
            for name,h in hashes
        ),
        "Checkpoint integrity failed"
    )

    js(
        report/"run_manifest.json",
        {
            "scope":"APPROVED_REAL_BERKA_72_FEATURE_PILOT",
            "approval_reference":approval["approval_reference"],
            "weekly_sha256":approval["weekly_sha256"],
            "model_files":len(hashes),
            "official_main_model":False,
            "final_test_evaluated":False
        }
    )

    print(
        "REAL DATA PILOT COMPLETED; model files:",
        len(hashes),
        flush=True
    )

if __name__=="__main__":
    main()
