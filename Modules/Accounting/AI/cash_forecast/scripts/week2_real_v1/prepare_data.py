import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2])
)

from src.week2_real_v1.common import *

from collections import Counter

from src.week2_real_v1.feature_pipeline import (
    history_features,
    calendar_features
)


def main():

    required = [
        "data/processed/weekly_cashflow_candidates.csv",
        "data/raw/berka/trans.csv",
        "docs/candidate_accounts.csv",
        "docs/feature_registry.csv",
        "docs/g0_g1_readiness_checklist.csv",
        "docs/split_reproducibility_hashes.csv",
        "docs/horizon_eligibility_summary.csv",
        "configs/experiment_design.json",
        "configs/temporal_split_spec.json",
        "configs/feature_spec.json",
        "configs/model_search_space.json",
        "configs/baseline_ablation_spec.json",
        "configs/evaluation_spec.json"
    ]

    for p in required:
        need((R/p).is_file(),"Missing input: "+p)

    paths = set(required)

    for folder in ("data/raw","data/processed"):

        paths.update(
            p.relative_to(R).as_posix()
            for p in (R/folder).rglob("*")
            if p.is_file()
            and p.suffix.lower() in (".csv",".xlsx")
        )

    before = {
        p:sha(R/p)
        for p in sorted(paths)
    }

    old = {
        r["relative_path"]:r["sha256"]
        for r in read_csv(
            "docs/split_reproducibility_hashes.csv"
        )
    }

    missing_known = [
        p for p in old
        if p.startswith(
            ("data/raw/","data/processed/")
        )
        and not (R/p).is_file()
    ]

    need(
        not missing_known,
        "Week 1 data missing: "+str(missing_known)
    )

    mismatches = [
        p for p in before
        if p in old and before[p]!=old[p]
    ]

    need(
        not mismatches,
        "Week 1 hash mismatch: "+str(mismatches)
    )

    table(
        O/"input_hashes.csv",
        ["path","sha256","recorded_week1_match"],
        [
            (
                p,h,
                "MATCH" if p in old
                else "NO_WEEK1_RECORD"
            )
            for p,h in before.items()
        ]
    )

    series,folds,cap,selection,design = load_weekly()

    registry = read_csv("docs/feature_registry.csv")

    allowed = {
        "LAG",
        "ROLLING",
        "MISSINGNESS",
        "CALENDAR"
    }

    names = [
        r["feature_name"]
        for r in registry
        if r["feature_group"] in allowed
    ]

    need(
        len(registry)==110
        and len(names)==72
        and len(set(names))==72,
        "Feature registry changed"
    )

    availability,counts = Counter(),Counter()

    n = 0
    coverage = []

    with (D/"features.csv").open(
        "x",encoding="utf-8",newline=""
    ) as ff, (D/"weekly_targets.csv").open(
        "x",encoding="utf-8",newline=""
    ) as lf, (D/"split_membership.csv").open(
        "x",encoding="utf-8",newline=""
    ) as sf:

        fw,lw,sw = (
            csv.writer(ff),
            csv.writer(lf),
            csv.writer(sf)
        )

        fw.writerow(["sample_id"]+names)

        lw.writerow([
            "sample_id",
            "account_id",
            "origin_week_end",
            "step",
            "target_week_end",
            "origin_usable",
            "history12_complete",
            "target_usable",
            "path_complete",
            "y_inflow",
            "y_outflow",
            "y_net"
        ])

        sw.writerow([
            "fold",
            "role",
            "sample_id"
        ])

        for a,weeks in series.items():

            coverage.append(
                sum(
                    flow(weeks,d) is not None
                    for d in weeks
                    if d+D6 <= selection
                )
            )

            for origin in sorted(weeks):

                hist = history_features(
                    weeks,origin
                )

                complete12 = all(
                    flow(weeks,origin-i*W) is not None
                    for i in range(12)
                )

                first = origin+W

                for h in range(1,13):

                    target = origin+h*W
                    end = target+D6

                    if end > cap:
                        break

                    members = [
                        (fid,"TRAIN") if end<=tr
                        else (fid,"VALIDATION")
                        for fid,tr,vs,ve in folds
                        if end<=tr
                        or (first>=vs and end<=ve)
                    ]

                    if not members:
                        continue

                    f = hist|calendar_features(target)

                    need(
                        set(f)==set(names),
                        "Feature schema mismatch"
                    )

                    key = f"{a}|{origin+D6}|{h:02d}"

                    v = flow(weeks,target)

                    path_ok = all(
                        flow(weeks,origin+i*W) is not None
                        for i in range(1,h+1)
                    )

                    fw.writerow(
                        [key]+[f[k] for k in names]
                    )

                    lw.writerow([
                        key,
                        a,
                        origin+D6,
                        h,
                        end,
                        flow(weeks,origin) is not None,
                        complete12,
                        v is not None,
                        path_ok,
                        *(
                            [v[0],v[1],v[0]-v[1]]
                            if v is not None
                            else [None]*3
                        )
                    ])

                    n += 1

                    availability.update(
                        k for k in names
                        if f[k] is not None
                    )

                    for fid,role in members:

                        sw.writerow([
                            fid,role,key
                        ])

                        counts[fid,role,h,"rows"] += 1

                        counts[fid,role,h,"target_ok"] += int(
                            v is not None
                        )

                        counts[fid,role,h,"history12_target"] += int(
                            complete12 and v is not None
                        )

    table(
        O/"feature_availability.csv",
        [
            "feature",
            "group",
            "status",
            "available_rows",
            "total_rows"
        ],
        [
            (
                r["feature_name"],
                r["feature_group"],
                "PILOT" if r["feature_name"] in names else "BLOCKED",
                availability[r["feature_name"]],
                n
            )
            for r in registry
        ]
    )

    table(
        O/"split_summary.csv",
        [
            "fold","role","step","rows",
            "target_ok","history12_target"
        ],
        [
            (
                fid,role,h,
                *[
                    counts[fid,role,h,k]
                    for k in (
                        "rows",
                        "target_ok",
                        "history12_target"
                    )
                ]
            )
            for fid,*_ in folds
            for role in ("TRAIN","VALIDATION")
            for h in range(1,13)
        ]
    )

    gate = read_csv(
        "docs/g0_g1_readiness_checklist.csv"
    )

    table(
        O/"gate_review.csv",
        [
            "requirement",
            "week1_status",
            "remaining_action"
        ],
        [
            (
                r["check_id"],
                r["status"],
                r["remaining_action"]
            )
            for r in gate
        ]
    )

    data_summary = {
        "scope":"REAL_BERKA_CONDITIONAL_PILOT",
        "series":len(series),
        "series_104_conditional":sum(
            x>=104 for x in coverage
        ),
        "minimum_conditional_weeks":min(coverage),
        "pretest_step_rows":n,
        "pilot_features":len(names),
        "blocked_features":38,
        "raw_files":sum(
            p.startswith("data/raw/")
            for p in before
        ),
        "original_training_authorized":design["training_authorized"],
        "official_manifest":False,
        "final_test_evaluated":False
    }

    table(
        O/"data_summary.csv",
        ["item","value"],
        data_summary.items()
    )

    matrix_hashes = {
        p.name:sha(p)
        for p in D.glob("*.csv")
    }

    js(
        C/"data_manifest_draft.json",
        data_summary|{"input_sha256":before}
    )

    js(
        C/"split_manifest_draft.json",
        {
            "status":"CONDITIONAL_PILOT_NOT_APPROVED",
            "pretest_end":str(cap),
            "feature_columns":names,
            "local_directory":D.relative_to(R).as_posix(),
            "output_sha256":matrix_hashes
        }
    )

    need(
        before == {
            p:sha(R/p) for p in before
        },
        "Input changed"
    )

    txt(
        M/"GD1_DATA_FEATURE.md",
        f"# GD1 - Real Berka data pilot\n\n"
        f"20 fixed account proxies; {n} pretest step rows; "
        f"{len(names)}/110 features.\n"
        "Real feature, target and membership CSVs "
        "are local under data/splits.\n"
        "Missing amounts remain missing; no held-out scoring. "
        "G0/G1 and license approval pending.\n"
        "This is not an approved dataset manifest.\n"
    )

    print(
        "GD1 REAL DATA PILOT PASS",
        data_summary,
        flush=True
    )

if __name__=="__main__":
    main()
