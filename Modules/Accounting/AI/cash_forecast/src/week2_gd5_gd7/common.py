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


from types import SimpleNamespace
from io import StringIO

ORIGINAL_GD57 = R / "reports/week2_gd5_gd7" / RUN

ORIGINAL_DOCS = R / "docs/week2_gd5_gd7" / RUN

ORIGINAL_PRIVATE = PRIVATE / "gd5_gd7"


def verify_gd57():

    manifest = read(
        ORIGINAL_GD57 / "run_manifest.json"
    )

    verify(manifest["output_sha256"])

    need(
        sha(ORIGINAL_PRIVATE / "error_cases_real_private.csv")
        == manifest["private_error_cases_sha256"],
        "Original private error data changed"
    )

    need(
        manifest["final_test_evaluated"] is False,
        "Unexpected final test"
    )

    return manifest


def fmt(x):

    return f"{x:.2f}" if pd.notna(x) else "NA"


def check_csv(frame, path):

    actual = pd.read_csv(
        StringIO(frame.to_csv(index=False))
    )

    expected = pd.read_csv(path)

    pd.testing.assert_frame_equal(
        actual,
        expected,
        check_dtype=False,
        check_exact=False,
        rtol=1e-8,
        atol=1e-10
    )

    print("CSV PARITY: PASS", path.name)


def check_markdown(text, path):

    need(
        text.strip()
        == path.read_text(encoding="utf-8-sig").strip(),
        "Markdown parity failed: " + path.name
    )

    print("MARKDOWN PARITY: PASS", path.name)


def load_context():
    phase_manifest = verify_gd57()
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
    return SimpleNamespace(meta=meta, pred=pred, n=n, accounts=accounts, ai=ai, week=week, folds=folds, config=config, cp=cp, phase_manifest=phase_manifest)



def audit_phase(phase, ctx=None):

    if ctx is None:

        ctx = load_context()

    if phase == 5:

        from .confidence_interval import (
            calculate_intervals,
            render_report
        )

        ci, summary = calculate_intervals(ctx)

        check_csv(
            ci,
            ORIGINAL_GD57 / "confidence_intervals95.csv"
        )

        check_markdown(
            render_report(summary),
            ORIGINAL_DOCS / "GD5_CONFIDENCE_INTERVAL.md"
        )

    elif phase == 6:

        from .error_analysis import (
            analyze_errors,
            render_report
        )

        cases, redacted, summary = analyze_errors(ctx)

        check_csv(
            cases,
            ORIGINAL_PRIVATE / "error_cases_real_private.csv"
        )

        check_csv(
            redacted,
            ORIGINAL_GD57 / "error_cases_redacted.csv"
        )

        check_csv(
            summary,
            ORIGINAL_GD57 / "error_case_summary.csv"
        )

        check_markdown(
            render_report(summary),
            ORIGINAL_DOCS / "GD6_ERROR_ANALYSIS.md"
        )

    elif phase == 7:

        from .model_card import build_model_card

        card, support = build_model_card(ctx)

        check_csv(
            support,
            ORIGINAL_GD57 / "validation_support.csv"
        )

        check_markdown(
            card,
            ORIGINAL_DOCS / "GD7_MODEL_CARD.md"
        )

    else:

        raise ValueError("Expected GD5, GD6 or GD7")

    print(
        "GD" + str(phase)
        + " REFACTORED AUDIT: PASS"
    )


def audit_all():

    ctx = load_context()

    for phase in (5, 6, 7):

        audit_phase(phase, ctx)

    verify_gd57()

    paths = [
        R / "src/week2_gd5_gd7" / name
        for name in (
            "common.py",
            "confidence_interval.py",
            "error_analysis.py",
            "model_card.py"
        )
    ] + [
        R / "scripts/week2_gd5_gd7" / name
        for name in (
            "run_gd5.py",
            "run_gd6.py",
            "run_gd7.py",
            "run_gd5_gd7_refactored.py"
        )
    ]

    report = {

        "scope": "REFACTORED_EXPLORATORY_PILOT",

        "source_run": RUN,

        "source_manifest_sha256": sha(
            ORIGINAL_GD57 / "run_manifest.json"
        ),

        "source_runner_sha256": sha(
            R / "scripts/week2_gd5_gd7/run_gd5_gd7.py"
        ),

        "phase_parity": {
            "GD5": "PASS",
            "GD6": "PASS",
            "GD7": "PASS"
        },

        "numeric_comparison": {
            "rtol": 1e-8,
            "atol": 1e-10
        },

        "files": {
            p.relative_to(R).as_posix(): sha(p)
            for p in paths
        },

        "model_retraining": False,

        "final_test_evaluated": False
    }

    path = (
        R / "reports/week2_gd5_gd7_refactored"
        / RUN / "refactor_manifest.json"
    )

    text = json.dumps(
        report, indent=2
    ) + "\n"

    if path.exists():

        need(
            path.read_text(
                encoding="utf-8-sig"
            ).strip() == text.strip(),
            "Existing refactor manifest differs"
        )

    else:

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with path.open(
            "x",
            encoding="utf-8",
            newline="\n"
        ) as f:

            f.write(text)

    print("REFACTOR MANIFEST:", path)
    print("GD5-GD7 REFACTORED AUDIT: ALL PASS")
    print("Original results: PRESERVED")
    print("Model retraining: NOT EXECUTED")
    print("Final test: NOT EVALUATED")
