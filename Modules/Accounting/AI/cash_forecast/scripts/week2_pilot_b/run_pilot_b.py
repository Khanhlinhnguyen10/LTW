import argparse
import sys
import json
from pathlib import Path
from datetime import date, datetime, timezone
from functools import lru_cache

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.week2_real_v1.common import (
    R, C, D, O, V, W, D6, sha, need,
    read_json, flag, flow, load_weekly
)
from src.week2_real_v1.baseline_b1 import (
    predict_path, train_scale
)
from src.week2_real_v1.quantile_model import fit_quantiles
from src.week2_real_v1.metrics import (
    wape, mase, quantile_metrics
)

import numpy as np
import pandas as pd

PILOTS = {
    "PILOT_B1",
    "PILOT_B2_MEAN4",
    "PILOT_MAIN72",
    "PILOT_ABL1_NO_ROLLING",
    "PILOT_ABL2_DIRECT_NET_POINT"
}

TARGETS = ["y_inflow", "y_outflow"]

WEEKLY = "data/processed/weekly_cashflow_candidates.csv"


def verify(hashes):
    for name, expected in hashes.items():
        need(
            sha(R / name) == expected,
            "Hash mismatch: " + name
        )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--approval", type=Path)
    parser.add_argument(
        "--private-root",
        type=Path,
        required=True
    )

    args = parser.parse_args()

    print("\n===== VERIFY PREVIOUS EVIDENCE =====")

    gd4 = read_json(
        f"reports/{V}/gd4_sha256_manifest.json"
    )

    draft = read_json(
        f"configs/{V}/data_manifest_draft.json"
    )

    split = read_json(
        f"configs/{V}/split_manifest_draft.json"
    )

    cfg = read_json(
        f"configs/{V}/training_config.json"
    )

    prior = (
        gd4["previous_evidence_sha256"]
        | gd4["gd4_sha256"]
    )

    prior[f"reports/{V}/gd4_sha256_manifest.json"] = (
        sha(O / "gd4_sha256_manifest.json")
    )

    all_hash = prior | draft["input_sha256"] | {
        (D / k).relative_to(R).as_posix(): v
        for k, v in split["output_sha256"].items()
    }

    verify(prior)
    verify(all_hash)

    print("PASS prior evidence:", len(prior))
    print("PASS Week1 input hashes")

    # Require genuine, separately documented approval.
    # Do not alter the original G0/G1 configuration.

    if args.approval is None or not args.approval.is_file():

        print("\nPREPARED ONLY")
        print("Written scope approval / license evidence missing.")
        print("Training NOT EXECUTED")
        print("Checkpoint NOT SAVED")
        print("Approval path:", args.approval)
        return

    a = json.loads(
        args.approval.read_text(encoding="utf-8-sig")
    )

    need(
        a.get("scope") == "REAL_BERKA_72_FEATURE_PILOT"
        and a.get("weekly_sha256") == all_hash[WEEKLY]
        and all(
            a.get(k) is True for k in (
                "license_cleared",
                "point_in_time_limitation_accepted",
                "history12_rule_approved"
            )
        )
        and all(
            isinstance(a.get(k), str) and a[k].strip()
            for k in (
                "approved_by",
                "approval_reference",
                "leader_approval_reference",
                "lecturer_approval_reference",
                "license_reference"
            )
        )
        and set(a.get("approved_experiments", [])) == PILOTS,
        "Missing documented approval for exact pilot scope/data"
    )

    import lightgbm as lgb

    print("\n===== LOAD REAL DATA MATRIX =====")

    names = split["feature_columns"]

    availability = pd.read_csv(
        O / "feature_availability.csv"
    )

    rolling = set(
        availability.loc[
            availability.group == "ROLLING", "feature"
        ]
    )

    reduced = [x for x in names if x not in rolling]

    need(
        len(names) == 72
        and len(set(names)) == 72
        and len(reduced) == 24,
        "Unexpected feature schema"
    )

    need(
        cfg["seeds"] == [42, 102, 2026]
        and cfg["steps"] == list(range(1, 13)),
        "Unexpected seeds or forecasting steps"
    )

    x = pd.read_csv(D / "features.csv")

    y = pd.read_csv(
        D / "weekly_targets.csv",
        dtype={"account_id": str}
    )

    m = pd.read_csv(D / "split_membership.csv")

    need(
        x.sample_id.is_unique
        and y.sample_id.is_unique
        and not m.duplicated(["fold", "sample_id"]).any(),
        "Duplicate samples"
    )

    d = m.merge(
        y, on="sample_id", validate="many_to_one"
    ).merge(
        x, on="sample_id", validate="many_to_one"
    )

    need(len(d) == len(m), "Unmatched sample")

    series, folds, cap, _, design = load_weekly()

    need(
        str(cap) == split["pretest_end"]
        and set(d.fold) == {f[0] for f in folds}
        and set(d.role) == {"TRAIN", "VALIDATION"}
        and str(d.target_week_end.max()) <= str(cap)
        and d.step.isin(range(1, 13)).all(),
        "Invalid split or final test detected"
    )

    for fid, te, vs, ve in folds:

        tr = d[
            (d.fold == fid) & (d.role == "TRAIN")
        ]

        va = d[
            (d.fold == fid) & (d.role == "VALIDATION")
        ]

        need(
            (tr.target_week_end <= str(te)).all()
            and (va.origin_week_end >= str(vs-W+D6)).all()
            and (va.target_week_end <= str(ve)).all(),
            "Temporal split mismatch"
        )

    for k in (
        "history12_complete",
        "target_usable",
        "origin_usable"
    ):
        d[k] = d[k].map(flag)

    d = d[
        d.history12_complete
        & d.target_usable
        & d.origin_usable
    ].copy()

    need(
        np.isfinite(
            d[TARGETS + ["y_net"]].to_numpy()
        ).all()
        and np.allclose(
            d.y_inflow - d.y_outflow,
            d.y_net,
            rtol=0,
            atol=1e-6
        ),
        "Invalid targets"
    )

    need(
        (d[TARGETS] >= 0).all().all(),
        "Negative gross flows"
    )

    print("MAIN72 features:", len(names))
    print("ABL1 features:", len(reduced))
    print("Seeds:", cfg["seeds"])
    print("Final test excluded: PASS")

    run = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    private = args.private_root.resolve() / run

    need(
        not private.is_relative_to(
            R.parent.parent.parent.parent
        ),
        "Private outputs must be outside LTW"
    )

    report = O / "pilot_b" / run
    docs = R / "docs" / V / "pilot_b" / run

    for p in (private, report, docs):
        p.mkdir(parents=True, exist_ok=False)

    models = private / "checkpoints"
    models.mkdir()

    rows = []
    baseline = []
    quantile = []
    ablation = []
    checkpoints = []
    predrows = []
    ready = []

    @lru_cache(None)
    def scale(aid, te, j):

        weeks = series[aid]

        if j < 2:
            return train_scale(weeks, te, 1, j)

        for lag in (52, 4):

            es = []

            for day in weeks:

                if day + D6 > te:
                    continue

                a = flow(weeks, day)
                b = flow(weeks, day - lag * W)

                if a is not None and b is not None:

                    es.append(
                        abs(float(
                            (a[0]-a[1]) - (b[0]-b[1])
                        ))
                    )

            if es:
                s = float(np.mean(es))
                return s if s > 0 else None

        return None

    def baselines(frame, h):

        out = []

        for r in frame.itertuples():

            weeks = series[r.account_id]

            origin = (
                date.fromisoformat(r.origin_week_end) - D6
            )

            need(
                date.fromisoformat(r.target_week_end)
                == origin + h * W + D6,
                "Target week mismatch"
            )

            hist = [
                flow(weeks, origin - i * W)
                for i in range(4)
            ]

            _, p = predict_path(weeks, origin + W, h)

            need(
                p is not None
                and all(v is not None for v in hist),
                "Baseline unavailable on eligible sample"
            )

            out.append([
                list(map(float, p[-1])),
                np.asarray(hist, dtype=float).mean(axis=0)
            ])

        return np.asarray(out, float)

    def metrics(y, p, s):

        p = np.asarray(p)
        y = np.asarray(y)

        median = p[:, 1] if p.ndim == 2 else p

        mv, nm = mase(np.abs(y - median), s)

        result = dict(
            n_scored=len(y),
            wape=wape(y, median),
            mase=mv,
            n_mase=nm,
            n_interval=0
        )

        if p.ndim == 2:

            valid = np.isfinite(p).all(axis=1)

            result["n_interval"] = int(valid.sum())

            if valid.any():

                q = quantile_metrics(y[valid], p[valid])

                result.update(
                    pinball_p10=q["pinball"][0],
                    pinball_p50=q["pinball"][1],
                    pinball_p90=q["pinball"][2],
                    coverage80=q["coverage"],
                    interval_width=q["width"]
                )

        return result

    def predict(tr, va, target, cols, seed, prefix):

        if target != "y_net":

            p, ms, cross = fit_quantiles(
                tr[cols],
                tr[target],
                va[cols],
                seed,
                cfg["params"],
                cfg["num_boost_round"]
            )

        else:

            ms = []
            quant = []

            for q in (.1, .5, .9):

                params = dict(
                    cfg["params"],
                    objective="quantile",
                    metric="quantile",
                    alpha=q,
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
                    params,
                    lgb.Dataset(
                        tr[cols], label=tr[target]
                    ),
                    num_boost_round=cfg["num_boost_round"]
                )

                ms.append(model)

                quant.append(
                    model.predict(va[cols], num_threads=1)
                )

            raw = np.column_stack(quant)

            cross = int(
                np.any(
                    np.diff(raw, axis=1) < 0,
                    axis=1
                ).sum()
            )

            # Signed net forecasts can be negative.
            p = np.sort(raw, axis=1)

        need(
            np.isfinite(p).all(),
            "Invalid model predictions"
        )

        for q, model in zip((10, 50, 90), ms):

            path = models / (
                f"{prefix}_{target}_p{q}.txt"
            )

            model.save_model(str(path))

            checkpoints.append(dict(
                filename=path.name,
                sha256=sha(path)
            ))

        return p, cross

    def record(frame, meta, target, method, p):

        p = np.asarray(p)

        for i, (key, actual) in enumerate(
            zip(frame.sample_id, frame[target])
        ):

            values = (
                p[i] if p.ndim == 2
                else [np.nan, p[i], np.nan]
            )

            predrows.append(dict(
                **meta,
                target=target,
                method=method,
                sample_id=key,
                actual=actual,
                p10=values[0],
                p50=values[1],
                p90=values[2]
            ))

    print("\n===== EXECUTE GD2 GD3 GD4 =====")

    for fid, te, vs, ve in folds:

        for h in cfg["steps"]:

            sub = d[
                (d.fold == fid) & (d.step == h)
            ]

            tr = sub[sub.role == "TRAIN"]
            va = sub[sub.role == "VALIDATION"]

            meta = dict(fold=fid, step=h)

            ntr = len(tr)
            nv = len(va)

            status = (
                "SCORED" if ntr >= 20 and nv
                else "ABSTAIN"
            )

            ready.append(dict(
                **meta,
                n_train=ntr,
                n_val=nv,
                status=status
            ))

            if status == "ABSTAIN":
                continue

            # GD2 - REAL BASELINE COMPARISON

            bt = baselines(tr, h)
            bv = baselines(va, h)

            scales = [
                [scale(k, te, j) for k in va.account_id]
                for j in range(3)
            ]

            for b, method in enumerate((
                "PILOT_B1",
                "PILOT_B2_MEAN4"
            )):

                for j, target in enumerate(TARGETS):

                    pv = np.column_stack([
                        np.full(nv, np.nan),
                        bv[:, b, j],
                        np.full(nv, np.nan)
                    ])

                    residual = (
                        tr[target].to_numpy() - bt[:, b, j]
                    )

                    # Calibration uses training residuals only.

                    for aid in va.account_id.unique():

                        rt = residual[
                            tr.account_id.to_numpy() == aid
                        ]

                        ix = (
                            va.account_id.to_numpy() == aid
                        )

                        if len(rt) >= 20:

                            lo, hi = np.quantile(
                                rt, [.1, .9]
                            )

                            pv[ix, 0] = np.maximum(
                                0, bv[ix, b, j] + min(lo, 0)
                            )

                            pv[ix, 2] = (
                                bv[ix, b, j] + max(hi, 0)
                            )

                    baseline.append(dict(
                        **meta,
                        target=target,
                        method=method,
                        **metrics(
                            va[target], pv, scales[j]
                        )
                    ))

                    record(
                        va,
                        meta | {"seed": 0},
                        target,
                        method,
                        pv
                    )

                    for actual, p50 in zip(
                        va[target], pv[:, 1]
                    ):

                        rows.append(dict(
                            target=target,
                            method=method,
                            seed=0,
                            actual=actual,
                            p50=p50
                        ))

            # GD3 - LIGHTGBM QUANTILE
            # GD4 - ABL1 REMOVE ROLLING FEATURES

            for seed in cfg["seeds"]:

                mm = meta | {"seed": seed}

                results = {}

                for method, cols in (
                    ("PILOT_MAIN72", names),
                    ("PILOT_ABL1_NO_ROLLING", reduced)
                ):

                    for j, target in enumerate(TARGETS):

                        p, cross = predict(
                            tr,
                            va,
                            target,
                            cols,
                            seed,
                            f"{fid}_{h:02d}_{seed}_{method}"
                        )

                        score = metrics(
                            va[target], p, scales[j]
                        )

                        results[method, target] = p

                        quantile.append(dict(
                            **mm,
                            method=method,
                            target=target,
                            n_train=ntr,
                            crossing_before_repair=cross,
                            **score
                        ))

                        record(
                            va, mm, target, method, p
                        )

                        if method == "PILOT_MAIN72":

                            for actual, p50 in zip(
                                va[target], p[:, 1]
                            ):

                                rows.append(dict(
                                    target=target,
                                    method=method,
                                    seed=seed,
                                    actual=actual,
                                    p50=p50
                                ))

                for j, target in enumerate(TARGETS):

                    main = metrics(
                        va[target],
                        results["PILOT_MAIN72", target],
                        scales[j]
                    )

                    abl = metrics(
                        va[target],
                        results[
                            "PILOT_ABL1_NO_ROLLING", target
                        ],
                        scales[j]
                    )

                    for method, score in (
                        ("PILOT_MAIN72", main),
                        ("PILOT_ABL1_NO_ROLLING", abl)
                    ):

                        ablation.append(dict(
                            **mm,
                            experiment="REMOVE_ROLLING",
                            target=target,
                            method=method,
                            **score
                        ))

                # GD4 - ABL2 DIRECT SIGNED NET
                # Compare point forecasts, not net intervals.

                p, cross = predict(
                    tr,
                    va,
                    "y_net",
                    names,
                    seed,
                    f"{fid}_{h:02d}_{seed}_DIRECT_NET"
                )

                net_main = (
                    results[
                        "PILOT_MAIN72", "y_inflow"
                    ][:, 1]
                    - results[
                        "PILOT_MAIN72", "y_outflow"
                    ][:, 1]
                )

                for method, p50 in (
                    ("PILOT_MAIN72_NET_POINT", net_main),
                    ("PILOT_ABL2_DIRECT_NET_POINT", p[:, 1])
                ):

                    ablation.append(dict(
                        **mm,
                        experiment="DIRECT_NET_POINT",
                        target="y_net",
                        method=method,
                        **metrics(
                            va.y_net, p50, scales[2]
                        )
                    ))

                    record(
                        va, mm, "y_net", method, p50
                    )

                quantile.append(dict(
                    **mm,
                    target="y_net",
                    method="PILOT_ABL2_DIRECT_NET",
                    n_train=ntr,
                    crossing_before_repair=cross,
                    **metrics(
                        va.y_net, p, scales[2]
                    )
                ))

                record(
                    va,
                    mm,
                    "y_net",
                    "PILOT_ABL2_DIRECT_NET",
                    p
                )

            print(
                "DONE", fid,
                "step", h,
                "validation rows", nv,
                flush=True
            )

    need(
        bool(checkpoints)
        and bool(baseline)
        and bool(ablation),
        "No experiments scored"
    )

    print("\n===== SELECT PILOT BASELINE =====")

    totals = []

    for (target, method, seed), g in (
        pd.DataFrame(rows).groupby([
            "target", "method", "seed"
        ])
    ):

        totals.append(dict(
            target=target,
            method=method,
            seed=seed,
            n_scored=len(g),
            wape=wape(g.actual, g.p50)
        ))

    totals = pd.DataFrame(totals)

    choices = []

    for target in TARGETS:

        g = totals[
            (totals.target == target)
            & (totals.seed == 0)
        ].dropna(subset=["wape"])

        if len(g) == 2:

            best = g.sort_values(
                ["wape", "method"]
            ).iloc[0]

            choices.append(dict(
                target=target,
                selected_baseline=best.method,
                wape=best.wape,
                n_scored=best.n_scored
            ))

        else:

            choices.append(dict(
                target=target,
                selected_baseline="NOT_SELECTED"
            ))

    print("\n===== EXPORT EVIDENCE =====")

    for name, items in (
        ("readiness", ready),
        ("baseline_results", baseline),
        ("baseline_selection", choices),
        ("quantile_results", quantile),
        ("ablation_results", ablation),
        ("checkpoint_hashes", checkpoints)
    ):

        pd.DataFrame(items).to_csv(
            report / (name + ".csv"),
            index=False
        )

    totals.to_csv(
        report / "common_sample_wape.csv",
        index=False
    )

    pd.DataFrame(predrows).to_csv(
        private / "predictions.csv",
        index=False
    )

    for r in checkpoints:

        need(
            sha(models / r["filename"]) == r["sha256"],
            "Checkpoint SHA256 mismatch"
        )

    verify(all_hash)

    notes = {
        "GD2_PILOT_B.md":
            "Two statistical pilot baselines on common "
            "weekly validation samples. MEAN4 is not the "
            "original AR/AP B2. Residual intervals are 80%, "
            "calibrated on training only, and omitted for "
            "sparse accounts. Baseline selection uses "
            "aggregate validation WAPE.",

        "GD3_PILOT_B.md":
            "LightGBM P10/P50/P90; seeds 42, 102, 2026; "
            "72 features; fixed parameters, no tuning. "
            "Checkpoint SHA256 is recorded. Empty/small "
            "folds abstain. Weekly step forecasts are "
            "not cumulative quantiles.",

        "GD4_PILOT_B.md":
            "Two pilot alternatives: remove 48 rolling "
            "features (72 to 24); direct signed net compared "
            "with difference of gross P50s as point "
            "forecasts only. No coherent joint net interval "
            "or AR/AP ablation is claimed."
    }

    for name, body in notes.items():

        (docs / name).write_text(
            "# " + name[:-3] + "\n\n"
            + body
            + "\n\nValidation-only pilot. Original G0/G1 "
            "and 110-feature MAIN unchanged. "
            "No final test, no official completion.\n",
            encoding="utf-8"
        )

    evidence = {
        p.relative_to(R).as_posix(): sha(p)
        for p in [
            *report.glob("*.csv"),
            *docs.glob("*.md"),
            Path(__file__)
        ]
    }

    manifest = dict(
        scope="APPROVED_REAL_BERKA_72_FEATURE_PILOT",
        approval_sha256=sha(args.approval),
        weekly_sha256=all_hash[WEEKLY],
        official_main=False,
        final_test_evaluated=False,
        seeds=cfg["seeds"],
        model_files=len(checkpoints),
        evidence_sha256=evidence,
        private_predictions_sha256=sha(
            private / "predictions.csv"
        )
    )

    (report / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    print("\n===== PILOT B COMPLETED =====")
    print("Checkpoints:", len(checkpoints))
    print("Checkpoint SHA256: VERIFIED")
    print("Previous evidence: PRESERVED")
    print("Week1 inputs: UNCHANGED")
    print("Final test: NOT EVALUATED")
    print("Official B2/MAIN/ABL1/ABL2: NOT COMPLETED")

    print("\nREPORTS:", report)
    print("DOCS:", docs)
    print("PRIVATE:", private)

    print("\n===== BASELINE SELECTION =====")

    print(pd.DataFrame(choices).to_string(index=False))


if __name__ == "__main__":
    main()