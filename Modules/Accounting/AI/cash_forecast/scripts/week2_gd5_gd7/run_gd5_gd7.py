from pathlib import Path
import json
import hashlib
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[2]

RUN = "20261231T034318020623Z"
V = "week2_real_v1"

C = R / "configs" / V
D = R / "data/splits" / V

OLD = R / "reports" / V / "pilot_b_exploratory" / RUN

PRIVATE = (
    Path.home()
    / "LTW_LocalEvidence/week2_pilot_b_exploratory"
    / RUN
)

OUT = R / "reports/week2_gd5_gd7" / RUN
DOC = R / "docs/week2_gd5_gd7" / RUN
LOCAL = PRIVATE / "gd5_gd7"
CONF = R / "configs/week2_gd5_gd7" / RUN

N = 2000
BLOCKS = (4, 6)
BOOT_SEED = 20261231
SEEDS = (42, 102, 2026)

GROSS = ("y_inflow", "y_outflow")
KEY = ["fold", "step", "sample_id"]

MAIN = "PILOT_MAIN72"
B1 = "PILOT_B1"
B2 = "PILOT_B2_MEAN4"
ABL1 = "PILOT_ABL1_NO_ROLLING"
NET = "PILOT_MAIN72_NET_POINT"
ABL2 = "PILOT_ABL2_DIRECT_NET_POINT"


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(
            f, "sha256"
        ).hexdigest()


def read(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def verify(hashes):
    for name, expected in hashes.items():
        need(
            sha(R / name) == expected,
            "Hash mismatch: " + name
        )


def save_json(path, obj):
    path.write_text(
        json.dumps(
            obj,
            indent=2,
            allow_nan=False
        ) + "\n",
        encoding="utf-8"
    )


print("\n===== VERIFY GD1-GD4 =====")

m = read(OLD / "run_manifest.json")

q = read(
    OLD / "quality_review/quality_review_manifest.json"
)

need(
    q["source_run_manifest_sha256"]
    == sha(OLD / "run_manifest.json"),
    "Source manifest changed"
)

need(
    m["final_test_evaluated"] is False
    and m["official_main"] is False,
    "Unexpected source scope"
)

prior = read(
    R / "reports" / V / "gd4_sha256_manifest.json"
)

original = (
    prior["previous_evidence_sha256"]
    | prior["gd4_sha256"]
)

original[
    f"reports/{V}/gd4_sha256_manifest.json"
] = sha(
    R / f"reports/{V}/gd4_sha256_manifest.json"
)

draft = read(C / "data_manifest_draft.json")
split = read(C / "split_manifest_draft.json")
config = read(C / "training_config.json")

mat_hashes = {
    (D / k).relative_to(R).as_posix(): v
    for k, v in split["output_sha256"].items()
}

for hashes in (
    original,
    draft["input_sha256"],
    mat_hashes,
    m["evidence_sha256"],
    q["output_sha256"]
):
    verify(hashes)

predfile = PRIVATE / "predictions.csv"

need(
    sha(predfile)
    == m["private_predictions_sha256"]
    == q["predictions_sha256"],
    "Prediction hash mismatch"
)

cp = pd.read_csv(
    OLD / "checkpoint_hashes.csv"
)

need(
    len(cp) == m["model_files"]
    and cp.filename.is_unique,
    "Checkpoint count mismatch"
)

for r in cp.itertuples():

    need(
        sha(PRIVATE / "checkpoints" / r.filename)
        == r.sha256,
        "Checkpoint mismatch"
    )

print(
    "PASS: previous evidence, inputs and",
    len(cp),
    "checkpoints"
)

spec = read(R / "configs/evaluation_spec.json")

temporal = read(
    R / "configs/temporal_split_spec.json"
)

need(
    spec["bootstrap_replicates_proposed"] == N
    and spec["confidence_level"] == .95,
    "Unexpected evaluation spec"
)

need(
    spec["bootstrap_method"] == "PAIRED_SERIES_TIME_BLOCK",
    "Bootstrap design changed"
)

need(
    config["seeds"] == list(SEEDS),
    "Unexpected model seeds"
)

folds = {
    f["fold_id"]: f
    for f in temporal["folds"]
    if f["evaluation_type"] == "VALIDATION"
}

p = pd.read_csv(predfile)

need(
    not p.duplicated(
        KEY + ["target", "method", "seed"]
    ).any(),
    "Duplicate predictions"
)

need(
    set(p.fold) <= set(folds),
    "Final test prediction found"
)

labels = pd.read_csv(
    D / "weekly_targets.csv",
    dtype={"account_id": str}
)

members = pd.read_csv(
    D / "split_membership.csv"
)

need(
    labels.sample_id.is_unique,
    "Duplicate labels"
)


def extract(method, target, seed):

    a = p[
        (p.method == method)
        & (p.target == target)
        & (p.seed == seed)
    ]

    return a.sort_values(KEY).reset_index(drop=True)


base = extract(MAIN, GROSS[0], 42)

need(len(base) > 0, "No validation data")

meta = base[KEY].merge(
    labels[
        [
            "sample_id",
            "account_id",
            "origin_week_end",
            "target_week_end",
            "step",
            "origin_usable",
            "history12_complete",
            "target_usable",
            *GROSS,
            "y_net"
        ]
    ],
    on=["sample_id", "step"],
    validate="many_to_one"
).merge(
    members,
    on=["fold", "sample_id"],
    validate="one_to_one"
)

need(
    len(meta) == len(base)
    and meta[KEY].equals(base[KEY])
    and (meta.role == "VALIDATION").all(),
    "Validation alignment failed"
)

for col in (
    "origin_usable",
    "history12_complete",
    "target_usable"
):

    need(
        meta[col].astype(str).str.lower().eq("true").all(),
        "Ineligible sample"
    )

need(
    str(meta.target_week_end.max())
    <= split["pretest_end"],
    "Final test leakage"
)

origin = pd.to_datetime(meta.origin_week_end)
end = pd.to_datetime(meta.target_week_end)

cutoff = pd.to_datetime(
    meta.fold.map({
        f: v["train_end"]
        for f, v in folds.items()
    })
)

ve = pd.to_datetime(
    meta.fold.map({
        f: v["evaluation_end"]
        for f, v in folds.items()
    })
)

days = (origin - cutoff).dt.days.to_numpy()

need(
    (days >= 0).all()
    and (days % 7 == 0).all()
    and (days < 84).all()
    and (end <= ve).all()
    and (end > cutoff).all()
    and ((end-origin).dt.days == 7*meta.step).all(),
    "Temporal validation mismatch"
)

week = days // 7

pred = {}

for target in GROSS + ("y_net",):

    methods = (
        (B1, B2, MAIN, ABL1)
        if target in GROSS
        else (NET, ABL2)
    )

    for method in methods:

        seed = 0 if method in (B1, B2) else 42

        a = extract(method, target, seed)

        need(
            a[KEY].equals(base[KEY]),
            "Common sample mismatch " + method
        )

        need(
            np.allclose(
                a.actual,
                meta[target],
                rtol=0,
                atol=1e-6
            ),
            "Actual mismatch"
        )

        need(
            np.isfinite(a.p50).all(),
            "Nonfinite forecast"
        )

        if method in (MAIN, ABL1):

            need(
                np.isfinite(a[["p10","p90"]]).all().all()
                and (a.p10 <= a.p50).all()
                and (a.p50 <= a.p90).all(),
                "Invalid model interval"
            )

        if seed == 42:

            for s in SEEDS[1:]:

                b = extract(method, target, s)

                need(
                    b[KEY].equals(a[KEY])
                    and np.array_equal(
                        a[
                            ["actual","p10","p50","p90"]
                        ].to_numpy(),
                        b[
                            ["actual","p10","p50","p90"]
                        ].to_numpy(),
                        equal_nan=True
                    ),
                    "Seed predictions differ; revise GD5 seed policy"
                )

        pred[method, target] = a

accounts, ai = np.unique(
    meta.account_id.to_numpy(),
    return_inverse=True
)

n = len(meta)

print(
    "PASS: common validation rows:", n,
    "eligible account proxies:", len(accounts)
)

print(
    "PASS: three seed predictions identical;"
    " using seed 42 once"
)

# ======================================================
# GD5 - PAIRED SERIES TIME BLOCK BOOTSTRAP
# ======================================================

print("\n===== GD5 - CONFIDENCE INTERVAL 95% =====")


def div(a, b):

    a, b = np.broadcast_arrays(
        np.asarray(a, float),
        np.asarray(b, float)
    )

    return np.divide(
        a,
        b,
        out=np.full(a.shape, np.nan),
        where=b > 0
    )


pairs = [
    (t, r, MAIN, "BASELINE")
    for t in GROSS
    for r in (B1, B2)
]

pairs += [
    (t, ABL1, MAIN, "REMOVE_ROLLING")
    for t in GROSS
]

pairs += [
    ("y_net", NET, ABL2, "DIRECT_NET_POINT")
]

ci = []

for length in BLOCKS:

    rng = np.random.default_rng(
        BOOT_SEED + length
    )

    # Resample account proxies globally.
    A = rng.multinomial(
        len(accounts),
        np.full(len(accounts), 1/len(accounts)),
        size=N
    )

    W = A[:, ai].astype(float)

    block = week // length

    # Same time-block multiplicities for every model.
    for fold in folds:

        ix = np.flatnonzero(
            meta.fold.to_numpy() == fold
        )

        nb = 12 // length

        T = rng.multinomial(
            nb,
            np.full(nb, 1/nb),
            size=N
        )

        W[:, ix] *= T[:, block[ix]]

    block_keys = np.array([
        f"{f}:{b}"
        for f, b in zip(meta.fold, block)
    ])

    slices = {
        "ALL_WEEKLY_STEPS": np.ones(n, bool)
    }

    slices.update({
        f"WEEKLY_STEP_{h}": meta.step.to_numpy() == h
        for h in (4, 8, 12)
    })

    def emit(
        scope,
        target,
        reference,
        candidate,
        metric,
        unit,
        point,
        reps,
        mask
    ):

        k = int(mask.sum())

        ac = len(set(
            meta.account_id.to_numpy()[mask]
        ))

        nb = len(set(block_keys[mask]))

        finite = reps[np.isfinite(reps)]

        enough = (
            k >= 20 and ac >= 3 and nb >= 2
        )

        status = (
            "EXPLORATORY_CI"
            if enough and len(finite) >= int(.9*N)
            else (
                "NOT_EVALUABLE_SPARSE"
                if not enough
                else "UNSTABLE_REPLICATES"
            )
        )

        lo, hi = (
            np.quantile(finite, [.025, .975])
            if status == "EXPLORATORY_CI"
            else (np.nan, np.nan)
        )

        ci.append(dict(
            scope=scope,
            block_weeks=length,
            target=target,
            reference=reference,
            candidate=candidate,
            metric=metric,
            unit=unit,
            n_rows=k,
            n_account_proxies=ac,
            n_occupied_fold_blocks=nb,
            valid_replicates=len(finite),
            requested_replicates=N,
            estimate=float(point),
            ci95_low=lo,
            ci95_high=hi,
            status=status
        ))

    for scope, mask in slices.items():

        if not mask.any():
            continue

        Z = W[:, mask]

        # Paired comparison: baseline and ablation.
        for target, reference, candidate, experiment in pairs:

            y = meta[target].to_numpy()[mask]

            a = np.abs(
                y-pred[reference,target].p50.to_numpy()[mask]
            )

            b = np.abs(
                y-pred[candidate,target].p50.to_numpy()[mask]
            )

            aa = Z @ a
            bb = Z @ b

            denom = Z @ np.abs(y)

            d0 = np.abs(y).sum()

            for metric, unit, point, reps in [

                (
                    "WAPE_REDUCTION",
                    "percentage_points",
                    100*div(a.sum()-b.sum(), d0),
                    100*div(aa-bb, denom)
                ),

                (
                    "RELATIVE_WAPE_IMPROVEMENT",
                    "percent",
                    100*div(a.sum()-b.sum(), a.sum()),
                    100*div(aa-bb, aa)
                )
            ]:

                emit(
                    scope, target,
                    reference, candidate,
                    metric, unit,
                    point, reps, mask
                )

        # Confidence intervals for model WAPE and coverage.
        for (method, target), g in pred.items():

            y = meta[target].to_numpy()[mask]

            err = np.abs(
                y-g.p50.to_numpy()[mask]
            )

            emit(
                scope,
                target,
                "",
                method,
                "WAPE",
                "percent",
                100*div(err.sum(), np.abs(y).sum()),
                100*div(Z@err, Z@np.abs(y)),
                mask
            )

            if method not in (MAIN, ABL1):
                continue

            valid = (
                mask
                & g[["p10","p90"]].notna().all(axis=1).to_numpy()
            )

            hit = (
                (g.actual >= g.p10)
                & (g.actual <= g.p90)
            ).to_numpy()[valid].astype(float)

            ZZ = W[:, valid]

            emit(
                scope,
                target,
                "",
                method,
                "COVERAGE80",
                "percent",
                100*div(hit.sum(), len(hit)),
                100*div(ZZ@hit, ZZ.sum(axis=1)),
                valid
            )

    print(
        "GD5 bootstrap completed: block weeks",
        length
    )

ci = pd.DataFrame(ci)

if not (ci.status == "EXPLORATORY_CI").any():
    print("WARNING: No adequately supported CI.")

summary = ci[
    (ci.block_weeks == 4)
    & (ci.scope == "ALL_WEEKLY_STEPS")
    & (ci.metric == "RELATIVE_WAPE_IMPROVEMENT")
]

print(
    summary[
        [
            "target",
            "reference",
            "candidate",
            "estimate",
            "ci95_low",
            "ci95_high",
            "status"
        ]
    ].round(3).to_string(index=False)
)

# ======================================================
# GD6 - ANALYZE 20 REAL FORECAST ERRORS
# ======================================================

print("\n===== GD6 - REAL ERROR ANALYSIS =====")

features = pd.read_csv(
    D / "features.csv",
    usecols=[
        "sample_id",
        "inflow_rolling_mean_04",
        "outflow_rolling_mean_04"
    ]
)

feat = meta[["sample_id"]].merge(
    features,
    on="sample_id",
    validate="many_to_one"
)

need(
    len(feat) == n,
    "Missing history features"
)

cases = []

used_origins = set()
used_samples = set()

for target in GROSS:

    g = pred[MAIN, target].copy()

    for col in [
        "account_id",
        "origin_week_end",
        "target_week_end"
    ]:
        g[col] = meta[col]

    g["recent_mean4"] = feat[
        (
            "inflow"
            if target == "y_inflow"
            else "outflow"
        ) + "_rolling_mean_04"
    ]

    g["baseline_b1_p50"] = pred[B1, target].p50

    g["abs_error"] = (
        g.actual-g.p50
    ).abs()

    g = g[g.abs_error > 0].sort_values(
        ["abs_error", *KEY],
        ascending=[False, True, True, True]
    )

    picked = 0

    # Prefer distinct forecasting origins.
    # If insufficient, allow another step from
    # an existing origin but never duplicate the sample.

    for distinct_origin in (True, False):

        for r in g.itertuples(index=False):

            k = (r.fold, r.sample_id)

            org = (
                r.fold,
                r.account_id,
                r.origin_week_end
            )

            if (
                k in used_samples
                or (
                    distinct_origin
                    and org in used_origins
                )
            ):
                continue

            repeat = org in used_origins

            side = (
                "UNDERFORECAST"
                if r.p50 < r.actual
                else "OVERFORECAST"
            )

            interval = (
                "ABOVE_P90"
                if r.actual > r.p90
                else "BELOW_P10"
                if r.actual < r.p10
                else "WITHIN_P10_P90"
            )

            hist = r.recent_mean4

            if r.actual == 0:

                pattern = "ZERO_ACTUAL"

            elif r.p50 == 0:

                pattern = "ZERO_POINT_FORECAST"

            elif pd.notna(hist) and hist == 0:

                pattern = "POSITIVE_ACTUAL_AFTER_ZERO_MEAN4"

            elif (
                pd.notna(hist)
                and hist > 0
                and r.actual > 2*hist
            ):

                pattern = "ACTUAL_ABOVE_2X_MEAN4"

            elif (
                pd.notna(hist)
                and hist > 0
                and r.actual < .5*hist
            ):

                pattern = "ACTUAL_BELOW_HALF_MEAN4"

            else:

                pattern = "OTHER_LARGE_POINT_ERROR"

            cases.append(dict(
                case_id=f"E{len(cases)+1:02d}",
                target=target,
                fold=r.fold,
                step=r.step,
                sample_id=r.sample_id,
                account_id=r.account_id,
                origin_week_end=r.origin_week_end,
                target_week_end=r.target_week_end,
                actual=r.actual,
                p10=r.p10,
                p50=r.p50,
                p90=r.p90,
                abs_error=r.abs_error,
                baseline_b1_p50=r.baseline_b1_p50,
                baseline_b1_abs_error=abs(
                    r.actual-r.baseline_b1_p50
                ),
                relative_abs_error=(
                    r.abs_error/abs(r.actual)
                    if r.actual != 0
                    else np.nan
                ),
                recent_mean4=hist,
                direction=side,
                interval_position=interval,
                observed_pattern=pattern,
                repeated_origin=repeat,
                follow_up=(
                    "Check lag/history, transaction completeness "
                    "and missing AR/AP; cause unverified"
                )
            ))

            used_samples.add(k)
            used_origins.add(org)

            picked += 1

            if picked == 10:
                break

        if picked == 10:
            break

    need(
        picked == 10,
        "Fewer than 10 distinct nonzero-error cases for "+target
    )

cases = pd.DataFrame(cases)

redacted = cases[
    [
        "case_id",
        "target",
        "fold",
        "step",
        "direction",
        "interval_position",
        "observed_pattern",
        "repeated_origin",
        "follow_up"
    ]
]

error_summary = cases.groupby(
    [
        "target",
        "direction",
        "interval_position",
        "observed_pattern"
    ]
).size().reset_index(name="case_count")

print("GD6 cases:", len(cases))

print(
    cases.groupby(
        ["target","interval_position"]
    ).size().to_string()
)

print("\n===== GD6 ERROR SUMMARY =====")

print(error_summary.to_string(index=False))

# ======================================================
# GD7 - MODEL CARD
# ======================================================

print("\n===== GD7 - PREPARE MODEL CARD =====")

quality = pd.read_csv(
    OLD / "quality_review/quality_metrics.csv"
)

ready = pd.read_csv(
    OLD / "readiness.csv"
)

scored = ready[
    ready.status == "SCORED"
]

main_quality = quality[
    (quality.method == MAIN)
    & (quality.seed == 42)
]

need(
    len(main_quality) == 2,
    "Invalid quality evidence"
)

for r in main_quality.itertuples():

    g = pred[MAIN, r.target]

    value = (
        np.abs(g.actual-g.p50).sum()
        / np.abs(g.actual).sum()
    )

    need(
        np.isclose(value, r.wape),
        "Quality WAPE mismatch"
    )

fcounts = (
    scored.groupby("fold").val_count.sum()
    if "val_count" in scored
    else scored.groupby("fold").n_val.sum()
)

# Keep every new phase separate from GD1-GD4.

for path in (OUT, DOC, LOCAL, CONF):

    need(
        not path.exists(),
        "Output already exists; refusing overwrite: "+str(path)
    )

for path in (OUT, DOC, LOCAL, CONF):

    path.mkdir(parents=True)

print("\n===== EXPORT GD5-GD7 EVIDENCE =====")

ci.to_csv(
    OUT / "confidence_intervals95.csv",
    index=False
)

redacted.to_csv(
    OUT / "error_cases_redacted.csv",
    index=False
)

error_summary.to_csv(
    OUT / "error_case_summary.csv",
    index=False
)

# Detailed actual values and account IDs stay local.

cases.to_csv(
    LOCAL / "error_cases_real_private.csv",
    index=False
)

pd.DataFrame({
    "fold": fcounts.index,
    "n_scored": fcounts.values
}).to_csv(
    OUT / "validation_support.csv",
    index=False
)

save_json(
    CONF / "gd5_gd7_config.json",
    dict(
        scope="EXPLORATORY_PILOT_ONLY",
        source_run=RUN,
        bootstrap="PAIRED_ACCOUNT_PROXY_AND_FIXED_FOLD_ORIGIN_BLOCK",
        replicates=N,
        primary_block_weeks=4,
        sensitivity_block_weeks=6,
        bootstrap_seed=BOOT_SEED,
        confidence=.95,
        min_rows=20,
        min_account_proxies=3,
        min_occupied_blocks=2,
        min_valid_replicates=1800,
        block_rule_approved=False,
        model_seed_used=42,
        case_selection=(
            "10 gross-flow errors per target; "
            "distinct origins preferred; "
            "no repeated fold/sample"
        ),
        final_test_evaluated=False
    )
)


def fmt(x):
    return f"{x:.2f}" if pd.notna(x) else "NA"


# GD5 MARKDOWN REPORT

lines = [
    "# GD5 - Exploratory 95% confidence intervals",
    "",
    "Paired account-proxy and origin-time-block bootstrap;",
    "2,000 replicates per block length.",
    "",
    "Resample eligible account proxies globally and "
    "non-overlapping 4-week blocks within each fixed "
    "validation fold; 6-week sensitivity.",
    "",
    "One model seed only because all three matched exactly.",
    "Percentile interval: 2.5% and 97.5%.",
    "",
    "No final test, no refitting; fixed validation-selected baseline.",
    "No independence or formal coverage guarantee.",
    "",
    "Draft R21 block policy remains unapproved.",
    "Overlapping horizons and three imbalanced folds limit inference.",
    "",
    "Sparse or unstable slices abstain.",
    "20 rows, 3 proxies, 2 occupied blocks and 90% valid "
    "draws are local diagnostic rules.",
    "",
    "| Target | Reference | Candidate | Relative WAPE improvement % | 95% interval | Status |",
    "|---|---|---|---:|---|---|"
]

for r in summary.itertuples():

    lines.append(
        f"| {r.target} | {r.reference} | {r.candidate} | "
        f"{fmt(r.estimate)} | "
        f"[{fmt(r.ci95_low)}, {fmt(r.ci95_high)}] | "
        f"{r.status} |"
    )

lines += [
    "",
    "Intervals describe fixed-model validation performance, "
    "not a formal G1 or deployment decision.",
    "",
    "P10-P90 are 80% prediction intervals, "
    "not 95% confidence intervals.",
    "Weekly steps 4/8/12 are not cumulative horizons."
]

(DOC / "GD5_CONFIDENCE_INTERVAL.md").write_text(
    "\n".join(lines)+"\n",
    encoding="utf-8"
)

# GD6 MARKDOWN REPORT

lines = [
    "# GD6 - Analysis of 20 actual validation errors",
    "",
    "Ten large absolute errors per gross-flow target;",
    "distinct account/origin pairs preferred.",
    "",
    "Real validation errors selected diagnostically, "
    "not a representative random sample.",
    "",
    "Detailed monetary amounts, dates and account IDs "
    "stay outside LTW in error_cases_real_private.csv.",
    "",
    "Observed patterns are not established causal explanations.",
    "Original AR/AP, balance and five hard-case "
    "requirements remain unverified.",
    "",
    "| Target | Direction | Interval position | Observable pattern | Cases |",
    "|---|---|---|---|---:|"
]

for r in error_summary.itertuples():

    lines.append(
        f"| {r.target} | {r.direction} | "
        f"{r.interval_position} | {r.observed_pattern} | "
        f"{r.case_count} |"
    )

lines += [
    "",
    "Review source completeness, past-only history, "
    "extreme value effects and historical AR/AP if approved.",
    "",
    "Do not tune on the reserved final test.",
    "No rows imputed or fabricated."
]

(DOC / "GD6_ERROR_ANALYSIS.md").write_text(
    "\n".join(lines)+"\n",
    encoding="utf-8"
)

# GD7 MODEL CARD

lines = [
    "# GD7 - Model Card: ACC-AI-02 Cash Forecast Pilot B",
    "",
    "## 1. Model and intended use",
    "",
    "LightGBM quantile regression P10/P50/P90 on "
    "Berka account proxies.",
    "",
    "Academic validation-only weekly cash-flow experiment.",
    "Not an approved ERP production model, treasury decision "
    "tool or official 110-feature MAIN.",
    "",
    f"Source run: {RUN}.",
    f"Fixed seeds: {list(SEEDS)}.",
    f"Training rounds: {config['num_boost_round']}.",
    "",
    f"Actual saved checkpoints: {len(cp)} across MAIN72, "
    "rolling ablation and direct net.",
    "All checkpoint SHA256 hashes verified.",
    "",
    "Checkpoint list: source run checkpoint_hashes.csv.",
    "Model binaries remain local.",
    "",
    "## 2. Data and evaluation",
    "",
    f"{n} common weekly-step rows per target.",
    f"{len(accounts)} scored account proxies out of 20 candidates.",
    "",
    f"Validation rows by fold: {dict(fcounts)}.",
    f"Scored fold-step groups: {len(scored)}.",
    f"Abstained groups: {len(ready)-len(scored)}.",
    "",
    "No verified independent business entities, point-in-time "
    "invoice history, external balances or currency.",
    "",
    "No final holdout evaluation.",
    "",
    "72 of 110 features:",
    "- 14 lag features.",
    "- 48 rolling features.",
    "- 4 missingness features.",
    "- 6 calendar features.",
    "",
    "The other 38 features remain unavailable.",
    "",
    "Data-use permission was user-confirmed, "
    "not independently verified.",
    "Official G0/G1 pending.",
    "",
    "## 3. Model performance",
    "",
    "| Target | WAPE % | MAE | MASE | Coverage80 % |",
    "|---|---:|---:|---:|---:|"
]

for r in main_quality.itertuples():

    lines.append(
        f"| {r.target} | {fmt(100*r.wape)} | "
        f"{fmt(r.mae)} | {fmt(r.mase)} | "
        f"{fmt(100*r.coverage80)} |"
    )

lines += [
    "",
    "## 4. Baselines and ablation",
    "",
    "B1 Seasonal Naive and Mean4 substitute compared "
    "on common validation rows.",
    "",
    "Original AR/AP B2 not evaluated.",
    "",
    "ABL1 removes 48 rolling features, not AR/AP.",
    "",
    "ABL2 compares direct signed net to the difference "
    "of gross P50s as point forecasts only.",
    "",
    "## 5. Uncertainty",
    "",
    "See GD5_CONFIDENCE_INTERVAL.md and "
    "confidence_intervals95.csv for conditional "
    "95% validation diagnostics.",
    "",
    "Three identical seed predictions do not provide "
    "independent samples.",
    "",
    "Outflow coverage is below the draft 70% minimum.",
    "",
    "## 6. Error analysis and restrictions",
    "",
    f"{len(cases)} observed validation errors reviewed in GD6.",
    "Case-level monetary data remains local.",
    "",
    "No cumulative horizon quantile aggregation, "
    "coherent net interval, ending-balance forecast "
    "or official G1 approval.",
    "",
    "Require verified AR/AP and balances, approved split "
    "and block policy, and an untouched holdout before "
    "deployment or official claims.",
    "",
    "## 7. Reproducibility",
    "",
    "See source run_manifest.json, quality_review_manifest.json, "
    "checkpoint_hashes.csv, and this phase run_manifest.json.",
    "",
    "No retrospective tuning or modification to "
    "original model checkpoints was performed."
]

(DOC / "GD7_MODEL_CARD.md").write_text(
    "\n".join(lines)+"\n",
    encoding="utf-8"
)

# ======================================================
# VERIFY ALL EVIDENCE
# ======================================================

print("\n===== VERIFY OLD AND NEW EVIDENCE =====")

for hashes in (
    original,
    draft["input_sha256"],
    mat_hashes,
    m["evidence_sha256"],
    q["output_sha256"]
):

    verify(hashes)

need(
    sha(predfile) == m["private_predictions_sha256"],
    "Prediction changed"
)

files = [
    *OUT.glob("*.csv"),
    *DOC.glob("*.md"),
    *CONF.glob("*.json"),
    Path(__file__)
]

hashes = {
    f.relative_to(R).as_posix(): sha(f)
    for f in files
}

save_json(
    OUT / "run_manifest.json",
    dict(
        scope="EXPLORATORY_PILOT_ONLY",
        source_run=RUN,
        source_manifest_sha256=sha(
            OLD / "run_manifest.json"
        ),
        quality_manifest_sha256=sha(
            OLD / "quality_review/quality_review_manifest.json"
        ),
        private_error_cases_sha256=sha(
            LOCAL / "error_cases_real_private.csv"
        ),
        output_sha256=hashes,
        bootstrap_rows=len(ci),
        error_cases=len(cases),
        final_test_evaluated=False,
        official_completion=False
    )
)

verify(hashes)

print("\n===== GD5-GD7 EXPLORATORY EVIDENCE EXPORTED =====")

print("GD5 bootstrap result rows:", len(ci))

print("GD5 CI status counts:")
print(ci.status.value_counts().to_string())

print("GD6 real error cases:", len(cases))
print("GD7 Model Card: CREATED")

print(
    "Evidence files including runner and manifest:",
    len(hashes)+1
)

print("Old evidence/input hashes: VERIFIED")
print("New evidence hashes: VERIFIED")
print("Final test: NOT EVALUATED")

print("\nREPORTS:", OUT)
print("DOCS:", DOC)
print("PRIVATE:", LOCAL)