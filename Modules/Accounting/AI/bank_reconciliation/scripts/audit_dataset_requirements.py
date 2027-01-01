
import argparse
import json
from pathlib import Path

import pandas as pd


def read_json(path):
    if not path.is_file():
        raise FileNotFoundError(path)

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def read_csv(path):
    if not path.is_file():
        raise FileNotFoundError(path)

    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data-root",
        required=True
    )

    args = parser.parse_args()

    root = Path(args.data_root)

    bench = root / "BenchRec"
    mote = root / "MoteML"
    reports = root / "assessment_reports"

    reports.mkdir(
        parents=True,
        exist_ok=True
    )

    # Load existing evidence.

    generation = read_json(
        bench / "reports"
        / "candidate_generation_v2_summary.json"
    )

    coverage = read_json(
        bench / "reports"
        / "candidate_coverage_v2_summary.json"
    )

    components = read_json(
        bench / "reports"
        / "split_group_feasibility_summary.json"
    )

    bench_split = read_json(
        bench / "splits"
        / "split_metadata.json"
    )

    mote_split = read_json(
        mote / "splits"
        / "split_metadata.json"
    )

    hard_cases = read_json(
        reports / "hard_case_audit_summary.json"
    )

    bench_distribution = read_csv(
        bench / "splits"
        / "split_summary.csv"
    )

    mote_distribution = read_csv(
        mote / "splits"
        / "split_summary.csv"
    )

    bench_leakage = read_csv(
        bench / "splits"
        / "leakage_report.csv"
    )

    mote_leakage = read_csv(
        mote / "splits"
        / "leakage_report.csv"
    )

    contexts = read_csv(
        bench / "candidate_preparation"
        / "draft_contexts.csv"
    )

    candidates = read_csv(
        bench / "candidate_preparation"
        / "draft_candidate_pool_v2.csv"
    )

    labels = read_csv(
        bench / "candidate_preparation"
        / "draft_candidate_label_audit_v2.csv"
    )

    # Validate consistency across evidence.

    if contexts["context_id"].duplicated().any():
        raise ValueError("Duplicate context IDs.")

    if candidates["candidate_id"].duplicated().any():
        raise ValueError("Duplicate candidate IDs.")

    if labels["candidate_id"].duplicated().any():
        raise ValueError("Duplicate label IDs.")

    if len(contexts) != generation["total_contexts"]:
        raise ValueError("Context count mismatch.")

    if len(candidates) != generation["candidate_objects"]:
        raise ValueError("Candidate count mismatch.")

    if len(candidates) != coverage["total_candidates"]:
        raise ValueError("Coverage count mismatch.")

    if set(candidates["candidate_id"]) != set(
        labels["candidate_id"]
    ):
        raise ValueError("Candidate/label mismatch.")

    candidate_context_map = candidates.set_index(
        "candidate_id"
    )["context_id"]

    expected_contexts = labels[
        "candidate_id"
    ].map(candidate_context_map)

    if not expected_contexts.eq(
        labels["context_id"]
    ).all():
        raise ValueError(
            "Candidate/label context mismatch."
        )

    if not set(candidates["context_id"]).issubset(
        set(contexts["context_id"])
    ):
        raise ValueError("Unknown candidate context.")

    if pd.to_numeric(
        bench_distribution["contexts"]
    ).sum() != len(contexts):
        raise ValueError("Split context count mismatch.")

    if pd.to_numeric(
        bench_distribution["candidate_objects"]
    ).sum() != len(candidates):
        raise ValueError("Split candidate count mismatch.")

    # Count only explicitly verified labels.

    verified = labels[
        labels["review_status"]
        .str.upper().eq("VERIFIED")
        & labels["relevance_label"].isin(["0", "1"])
    ]

    verified_positive = int(
        verified["relevance_label"].eq("1").sum()
    )

    verified_negative = int(
        verified["relevance_label"].eq("0").sum()
    )

    verified_hard = int(
        (
            verified["relevance_label"].eq("0")
            & verified["is_hard_negative"]
            .str.lower().eq("true")
        ).sum()
    )

    hard_percent = (
        verified_hard / verified_negative * 100
        if verified_negative
        else None
    )

    draft_distribution = {
        str(key): int(value)
        for key, value in labels[
            "draft_label_status"
        ].value_counts().items()
    }

    if draft_distribution != coverage[
        "draft_label_distribution"
    ]:
        raise ValueError(
            "Draft label distribution mismatch."
        )

    # Verify recorded ID overlap checks.

    def check_leakage(frame):

        if frame.empty:
            raise ValueError("Empty leakage report.")

        columns = set(frame.columns)

        # BenchRec: one row per leakage check.

        bench_columns = {
            "split_a",
            "split_b",
            "check_type",
            "overlap_count",
            "passed"
        }

        # MoteML: three checks per split pair.

        mote_overlap_columns = [
            "context_overlap",
            "entity_overlap",
            "reference_ledger_overlap"
        ]

        mote_columns = {
            "split_a",
            "split_b",
            *mote_overlap_columns
        }

        def validate_counts(values):

            numbers = pd.to_numeric(
                values,
                errors="raise"
            )

            if (
                numbers.isna().any()
                or numbers.lt(0).any()
                or numbers.mod(1).ne(0).any()
            ):
                raise ValueError(
                    "Invalid leakage overlap count."
                )

            return numbers

        def validate_split_pairs(data, expected_pairs):

            actual_pairs = [
                frozenset((a, b))
                for a, b in zip(
                    data["split_a"],
                    data["split_b"]
                )
            ]

            if set(actual_pairs) != expected_pairs:
                raise ValueError(
                    "Unexpected or missing split pairs."
                )

            return actual_pairs

        # FORMAT 1: BenchRec.

        if bench_columns.issubset(columns):

            expected_pairs = {
                frozenset((
                    "draft_train",
                    "draft_validation"
                )),
                frozenset((
                    "draft_train",
                    "draft_test"
                )),
                frozenset((
                    "draft_validation",
                    "draft_test"
                ))
            }

            expected_checks = {
                "context_id",
                "strict_component_id",
                "historical_group_id",
                "reference_ledger_id",
                "candidate_ledger_id",
                "combined_ledger_id",
                "candidate_id"
            }

            pairs = validate_split_pairs(
                frame,
                expected_pairs
            )

            actual_checks = list(zip(
                pairs,
                frame["check_type"]
            ))

            required_checks = {
                (pair, check)
                for pair in expected_pairs
                for check in expected_checks
            }

            if (
                len(actual_checks) != 21
                or set(actual_checks) != required_checks
            ):
                raise ValueError(
                    "Incomplete or duplicate BenchRec checks."
                )

            overlaps = validate_counts(
                frame["overlap_count"]
            )

            passed_values = (
                frame["passed"]
                .str.strip()
                .str.lower()
            )

            if not passed_values.isin(
                ["true", "false"]
            ).all():
                raise ValueError(
                    "Invalid BenchRec passed value."
                )

            return {
                "checks": len(frame),
                "total_overlap": int(
                    overlaps.sum()
                ),
                "passed": bool(
                    overlaps.eq(0).all()
                    and passed_values.eq("true").all()
                )
            }

        # FORMAT 2: MoteML.

        if mote_columns.issubset(columns):

            expected_pairs = {
                frozenset((
                    "train",
                    "validation"
                )),
                frozenset((
                    "train",
                    "test"
                )),
                frozenset((
                    "validation",
                    "test"
                ))
            }

            pairs = validate_split_pairs(
                frame,
                expected_pairs
            )

            if (
                len(pairs) != 3
                or len(set(pairs)) != 3
            ):
                raise ValueError(
                    "Incomplete or duplicate MoteML pairs."
                )

            overlap_data = frame[
                mote_overlap_columns
            ].apply(validate_counts)

            total_overlap = int(
                overlap_data.sum().sum()
            )

            check_count = int(
                overlap_data.size
            )

            return {
                "checks": check_count,
                "total_overlap": total_overlap,
                "passed": bool(
                    overlap_data.eq(0).all().all()
                )
            }

        # Never assume missing evidence means zero overlap.

        raise ValueError(
            "Unsupported leakage report schema: "
            + str(sorted(columns))
        )


    bench_checks = check_leakage(
        bench_leakage
    )

    mote_checks = check_leakage(
        mote_leakage
    )

    bench_draft_test = int(
        bench_split["draft_test_contexts"]
    )

    mote_eligible = int(
        pd.to_numeric(
            mote_distribution["contexts"]
        ).sum()
    )

    # Support draft split names used by
    # either source.

    mote_test_rows = mote_distribution[
        mote_distribution["split"]
        .str.lower()
        .isin(["test", "draft_test"])
    ]

    if len(mote_test_rows) != 1:
        raise ValueError(
            "Cannot identify MoteML draft test."
        )

    mote_draft_test = int(
        mote_test_rows.iloc[0]["contexts"]
    )

    # No exploratory partition is accepted
    # as an official independent test set.

    official_test_contexts = 0

    requirements = [
        {
            "requirement_id": "DATA-CONTEXT",
            "requirement": "Context count",
            "threshold": ">=500",
            "observed": len(contexts),
            "status": (
                "DRAFT_COUNT_MET"
                if len(contexts) >= 500
                else "NOT_MET"
            ),
            "note": (
                "Reference-conditioned exploratory "
                "sample; not an approved dataset."
            )
        },
        {
            "requirement_id": "DATA-CANDIDATE",
            "requirement": "Candidate objects",
            "threshold": ">=2000",
            "observed": len(candidates),
            "status": (
                "DRAFT_COUNT_MET"
                if len(candidates) >= 2000
                else "NOT_MET"
            ),
            "note": (
                "V2 pool; open balance and cutoff "
                "remain unverified."
            )
        },
        {
            "requirement_id": "DATA-LABEL",
            "requirement": "Verified labeled pairs",
            "threshold": ">=5000",
            "observed": len(verified),
            "status": (
                "MET"
                if len(verified) >= 5000
                else "NOT_MET"
            ),
            "note": (
                "Draft reference labels are excluded."
            )
        },
        {
            "requirement_id": "DATA-TEST",
            "requirement": "Official test contexts",
            "threshold": ">=100",
            "observed": official_test_contexts,
            "status": "NOT_MET",
            "note": (
                "Draft test partitions are not "
                "independent official test sets."
            )
        },
        {
            "requirement_id": "DATA-HARD-NEGATIVE",
            "requirement": "Verified hard negatives",
            "threshold": ">=30%",
            "observed": hard_percent,
            "status": (
                "NOT_MEASURABLE"
                if hard_percent is None
                else (
                    "MET"
                    if hard_percent >= 30
                    else "NOT_MET"
                )
            ),
            "note": (
                "Requires verified negative labels."
            )
        },
        {
            "requirement_id": "DATA-GROUP-SPLIT",
            "requirement": "Group split",
            "threshold": "Required",
            "observed": "Both sources",
            "status": "DRAFT_COMPLETED",
            "note": (
                "Official split not approved."
            )
        },
        {
            "requirement_id": "DATA-LEAKAGE",
            "requirement": "Leakage audit",
            "threshold": "Required",
            "observed": (
                bench_checks["checks"]
                + mote_checks["checks"]
            ),
            "status": (
                "PARTIAL_CHECKS_PASSED"
                if (
                    bench_checks["passed"]
                    and mote_checks["passed"]
                )
                else "FAILED"
            ),
            "note": (
                "Entity aliases, duplicate text "
                "and remaining leakage risks "
                "require review."
            )
        },
        {
            "requirement_id": "DATA-HARD-CASES",
            "requirement": "Required hard cases",
            "threshold": "Required",
            "observed": (
                hard_cases[
                    "all_required_hard_cases_verified"
                ]
            ),
            "status": "NOT_VERIFIED",
            "note": (
                "Evidence matrix available."
            )
        },
        {
            "requirement_id": "DATA-NO-MATCH",
            "requirement": "Verified no-match",
            "threshold": "Required",
            "observed": (
                hard_cases[
                    "verified_no_match_contexts"
                ]
            ),
            "status": "NOT_VERIFIED",
            "note": (
                "Missing target is not no-match."
            )
        },
        {
            "requirement_id": "DATA-LICENSE",
            "requirement": "Source usage rights",
            "threshold": "Required",
            "observed": "Pending",
            "status": "NOT_VERIFIED",
            "note": (
                "Full source-specific rights "
                "require confirmation."
            )
        },
        {
            "requirement_id": "DATA-MANIFEST",
            "requirement": "Manifest and SHA256",
            "threshold": "Required",
            "observed": "Existing manifest",
            "status": "UPDATE_REQUIRED",
            "note": (
                "Supplementary evidence must be "
                "included and rehashed."
            )
        }
    ]

    matrix = pd.DataFrame(requirements)

    summary = {
        "task_id": "ACC-AI-01",
        "flow_id": "ACC-MF-06",
        "status": "DRAFT_PENDING_G0",
        "scope": "WEEK_1_DATA_PREPARATION",
        "sources": [
            "BenchRec",
            "MoteML"
        ],
        "benchrec": {
            "exploratory_contexts": len(contexts),
            "candidate_objects": len(candidates),
            "strict_components": components[
                "strict_ledger_components"
            ]["component_count"],
            "reference_coverage_percent": coverage[
                "reference_coverage_percent"
            ],
            "coverage_by_reference_type": coverage[
                "coverage_by_reference_type"
            ],
            "draft_label_distribution": (
                draft_distribution
            ),
            "draft_test_contexts": bench_draft_test,
            "leakage": bench_checks
        },
        "moteml": {
            "eligible_draft_contexts": mote_eligible,
            "draft_test_contexts": mote_draft_test,
            "leakage": mote_checks,
            "candidate_pool_created": False
        },
        "verified_labels": {
            "positive": verified_positive,
            "negative": verified_negative,
            "hard_negative": verified_hard,
            "total": len(verified),
            "hard_negative_percent": hard_percent
        },
        "official_test_contexts": (
            official_test_contexts
        ),
        "official_training_split": False,
        "entity_mapping_fully_verified": False,
        "source_rights_fully_verified": False,
        "open_balance_verified": False,
        "official_cutoff_verified": False,
        "requirements_satisfied": False,
        "approval": {
            "G0": "PENDING",
            "G1": "NOT_COMPLETED"
        },
        "requirements": requirements
    }

    matrix_path = (
        reports / "dataset_requirement_matrix.csv"
    )

    summary_path = (
        reports / "dataset_requirement_summary.json"
    )

    matrix.to_csv(
        matrix_path,
        index=False,
        encoding="utf-8-sig"
    )

    summary_path.write_text(
        json.dumps(
            summary,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    print("=" * 65)
    print("ACC-AI-01 DATASET REQUIREMENT AUDIT")
    print("=" * 65)

    print("\n1. EVIDENCE CONSISTENCY")
    print("Context consistency: PASSED")
    print("Candidate consistency: PASSED")
    print("Label consistency: PASSED")
    print("Split consistency: PASSED")

    print("\n2. DATASET OVERVIEW")
    print("BenchRec contexts:", len(contexts))
    print("BenchRec candidates:", len(candidates))
    print("MoteML eligible contexts:", mote_eligible)

    print("\n3. VERIFIED LABELS")
    print("Positive:", verified_positive)
    print("Negative:", verified_negative)
    print("Hard negative:", verified_hard)
    print("Total:", len(verified))
    print("Hard negative percent:", hard_percent)

    print("\n4. SPLIT AND LEAKAGE")
    print("BenchRec:", bench_checks)
    print("MoteML:", mote_checks)
    print("BenchRec draft test:", bench_draft_test)
    print("MoteML draft test:", mote_draft_test)
    print("Official test contexts:", official_test_contexts)

    print("\n5. REQUIREMENT MATRIX")

    print(
        matrix[
            [
                "requirement_id",
                "threshold",
                "observed",
                "status"
            ]
        ].to_string(index=False)
    )

    print("\n6. OUTPUT FILES")
    print(matrix_path)
    print(summary_path)

    print("\n" + "=" * 65)
    print("DATASET REQUIREMENT AUDIT COMPLETED")
    print("Requirements satisfied: False")
    print("G0: PENDING")
    print("G1: NOT_COMPLETED")
    print("No raw data modified.")
    print("No model training performed.")
    print("=" * 65)



def audit_week2(root):
    mote = root / "MoteML"
    reports = root / "assessment_reports"
    prepared = mote / "candidate_preparation"
    strict = mote / "splits/week2_strict"
    previous = read_json(reports / "dataset_requirement_summary.json")
    generation = read_json(mote / "reports/candidate_generation_summary.json")
    coverage = read_json(mote / "reports/candidate_coverage_summary.json")
    hard = read_json(reports / "week2_hard_case_summary.json")
    split = read_json(strict / "split_metadata.json")
    contexts = read_csv(prepared / "draft_contexts.csv")
    candidates = read_csv(prepared / "draft_candidate_pool.csv")
    labels = read_csv(prepared / "draft_candidate_label_audit.csv")
    for frame, key in [(contexts, "context_id"), (candidates, "candidate_id"), (labels, "candidate_id")]:
        if frame.empty or frame[key].eq("").any() or frame[key].duplicated().any():
            raise ValueError(f"Invalid IDs: {key}")
    if set(candidates.candidate_id) != set(labels.candidate_id):
        raise ValueError("Candidate/label mismatch")
    if not labels.candidate_id.map(candidates.set_index("candidate_id").context_id).eq(labels.context_id).all():
        raise ValueError("Candidate/label context mismatch")
    if not set(candidates.context_id).issubset(set(contexts.context_id)):
        raise ValueError("Unknown candidate context")
    if len(contexts) != generation["total_contexts"] or len(candidates) != generation["candidate_objects"] or len(candidates) != coverage["total_candidates"]:
        raise ValueError("Evidence count mismatch")
    distribution = {k: int(v) for k, v in labels.draft_label_status.value_counts().items()}
    if distribution != coverage["draft_label_distribution"]:
        raise ValueError("Label distribution mismatch")
    verified = labels[labels.review_status.str.upper().eq("VERIFIED") & labels.relevance_label.isin(["0", "1"])]
    negative = int(verified.relevance_label.eq("0").sum())
    positive = int(verified.relevance_label.eq("1").sum())
    hard_count = int((verified.relevance_label.eq("0") & verified.is_hard_negative.str.lower().eq("true")).sum())
    if len(verified) != 0:
        raise ValueError("Verified label state changed; review approval evidence")
    parts = read_csv(strict / "split_summary.csv")
    if set(parts.split) != {"draft_train", "draft_validation", "draft_test"} or len(parts) != 3:
        raise ValueError("Invalid split names")
    counts = pd.to_numeric(parts.contexts, errors="raise")
    if counts.sum() != len(contexts) or pd.to_numeric(parts.candidate_objects).sum() != len(candidates):
        raise ValueError("Split counts mismatch")
    leakage = read_csv(strict / "leakage_report.csv")
    overlaps = pd.to_numeric(leakage.overlap_count, errors="raise")
    if len(leakage) != 21 or overlaps.lt(0).any() or overlaps.sum() != split["total_detected_overlap"]:
        raise ValueError("Leakage evidence mismatch")
    nonempty = bool(counts.gt(0).all())
    test_count = int(counts[parts.split.eq("draft_test")].iloc[0])
    if nonempty != split["all_partitions_nonempty"]:
        raise ValueError("Split metadata mismatch")
    requirements = [dict(row) for row in previous["requirements"]]
    updates = {
        "DATA-CONTEXT": (len(contexts), "DRAFT_COUNT_MET" if len(contexts) >= 500 else "NOT_MET", "MoteML exploratory contexts; independence not established."),
        "DATA-CANDIDATE": (len(candidates), "DRAFT_COUNT_MET" if len(candidates) >= 2000 else "NOT_MET", "Recorded amounts, not verified open balances."),
        "DATA-LABEL": (len(verified), "NOT_MET", "Historical references are not verified labels."),
        "DATA-GROUP-SPLIT": (split["strict_components"], "BLOCKED" if not nonempty else "DRAFT_ONLY", "Strict MoteML split; empty partitions invalidate evaluation."),
        "DATA-LEAKAGE": (len(leakage), "INCOMPLETE" if nonempty else "NOT_ESTABLISHED", "Zero overlap with empty partitions is not a valid independent split."),
        "DATA-HARD-CASES": (hard["synthetic_fixtures_generated"], "NOT_VERIFIED", "Synthetic fixtures prepared, not executed or official test evidence."),
        "DATA-MANIFEST": ("Week 2 inventory", "UPDATE_REQUIRED", "Build and verify manifest after audit.")
    }
    for row in requirements:
        if row["requirement_id"] in updates:
            row["observed"], row["status"], row["note"] = updates[row["requirement_id"]]
    summary = {**previous, "scope": "WEEK_2_DATA_PREPARATION", "requirements": requirements,
        "moteml": {"exploratory_contexts": len(contexts), "candidate_objects": len(candidates), "coverage": coverage,
                   "draft_label_distribution": distribution, "strict_split": split, "draft_test_contexts": test_count,
                   "hard_case_review": hard},
        "verified_labels": {"positive": positive, "negative": negative, "hard_negative": hard_count, "total": len(verified), "hard_negative_percent": None},
        "official_test_contexts": 0, "official_training_split": False, "requirements_satisfied": False}
    pd.DataFrame(requirements).to_csv(reports / "week2_dataset_requirement_matrix.csv", index=False, encoding="utf-8-sig")
    (reports / "week2_dataset_requirement_summary.json").write_text(json.dumps(summary, indent=4, allow_nan=False), encoding="utf-8")
    print(pd.DataFrame(requirements).to_string(index=False))
    print(json.dumps({"scope": summary["scope"], "contexts": len(contexts), "candidates": len(candidates), "strict_components": split["strict_components"], "draft_test_contexts": test_count, "verified_labels": len(verified), "approval": summary["approval"]}, indent=4))

def audit_g1(root):
    import hashlib
    from itertools import combinations

    mote = root / 'MoteML'
    reports = root / 'assessment_reports'
    part = mote / 'splits/week2_source_partition'
    cand = part / 'candidates'
    review = part / 'review_preparation'
    ext = part / 'extended_leakage_audit'
    previous = read_json(reports / 'week2_dataset_requirement_summary.json')
    split = read_json(part / 'split_metadata.json')
    generation = read_json(cand / 'candidate_generation_summary.json')
    coverage = read_json(cand / 'candidate_coverage_summary.json')
    selection = read_json(review / 'review_preparation_summary.json')
    screening = read_json(ext / 'extended_leakage_summary.json')

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    checked = {}
    def verify(path, expected):
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        require(actual == expected, f'Checksum mismatch: {path}')
        checked[path.relative_to(root).as_posix()] = actual

    for key, name in [('context_assignments', 'context_assignments.csv'),
                      ('ledger_assignments', 'ledger_assignments.csv'),
                      ('split_summary', 'split_summary.csv'), ('leakage_report', 'leakage_report.csv')]:
        verify(part / name, split['output_sha256'][key])
    for folder, evidence in [(cand, generation), (cand, coverage), (review, selection), (ext, screening)]:
        for name, digest in evidence['output_sha256'].items():
            verify(folder / name, digest)
    for name, digest in screening['input_sha256'].items():
        verify(mote / name.replace('\\', '/'), digest)
    for name, digest in selection['input_sha256'].items():
        verify(cand / name, digest)
    for key, name in [('bank','bank_transactions.csv'), ('payments','payment_references.csv'),
                      ('references','matching_references.csv'), ('ledger','ledger_invoices.csv')]:
        verify(mote / 'transformed' / name, split['input_sha256'][key])
    for evidence in (generation, coverage):
        for key, path in [('context_assignments', part / 'context_assignments.csv'),
                          ('ledger_assignments', part / 'ledger_assignments.csv'),
                          ('partition_metadata', part / 'split_metadata.json')]:
            verify(path, evidence['input_sha256'][key])
    verify(cand / 'candidate_generation_summary.json', coverage['input_sha256']['generation_summary'])

    contexts = read_csv(part / 'context_assignments.csv')
    ledgers = read_csv(part / 'ledger_assignments.csv')
    pool = read_csv(cand / 'draft_candidate_pool.csv')
    labels = read_csv(cand / 'draft_candidate_label_audit.csv')
    refs = read_csv(cand / 'candidate_reference_coverage.csv')
    queue = read_csv(review / 'train_review_queue.csv')
    aliases = read_csv(ext / 'entity_alias_review.csv')
    duplicates = read_csv(ext / 'transaction_duplicate_review.csv')
    for frame, key in [(contexts,'context_id'), (ledgers,'ledger_id'), (pool,'candidate_id'), (labels,'candidate_id'), (refs,'context_id')]:
        require(not frame.empty and not frame[key].eq('').any() and not frame[key].duplicated().any(), f'Invalid {key}')
    names = {'draft_train','draft_validation','draft_test'}
    require(set(contexts.split) == names and set(ledgers.split) == names, 'Invalid partitions')
    require(len(contexts) == split['total_contexts'] == generation['total_contexts'] == coverage['total_contexts'], 'Context count mismatch')
    require(len(ledgers) == split['total_ledger_rows'], 'Ledger count mismatch')
    require(len(pool) == generation['candidate_objects'] == coverage['total_candidates'], 'Candidate count mismatch')
    require(set(pool.candidate_id) == set(labels.candidate_id), 'Candidate label IDs mismatch')
    require(labels.candidate_id.map(pool.set_index('candidate_id').context_id).eq(labels.context_id).all(), 'Label context mismatch')
    require(set(pool.context_id) == set(contexts.context_id) == set(refs.context_id), 'Context coverage mismatch')
    context_split = contexts.set_index('context_id').split.to_dict()
    ledger_split = ledgers.set_index('ledger_id').split.to_dict()
    used = {name: set() for name in names}
    for row in pool.itertuples(index=False):
        ids = json.loads(row.ledger_ids)
        name = context_split[row.context_id]
        require(isinstance(ids, list) and bool(ids) and len(ids) == len(set(ids)), 'Invalid ledger group')
        require(all(ledger_split.get(i) == name for i in ids), 'Cross-split candidate ledger')
        used[name].update(ids)
    overlap = sum(len(used[a] & used[b]) for a,b in combinations(sorted(names),2))
    require(overlap == generation['candidate_ledger_overlap_count'] == 0, 'Candidate overlap')
    distribution = {str(k):int(v) for k,v in labels.draft_label_status.value_counts().items()}
    require(distribution == coverage['draft_label_distribution'], 'Label distribution mismatch')
    verified = labels[labels.review_status.str.upper().eq('VERIFIED') & labels.relevance_label.isin(['0','1'])]
    require(len(verified) == 0, 'Verified label state changed; independent review evidence required')
    require(len(queue) == selection['selected_pairs'] == screening['review_pairs'], 'Review count mismatch')
    require(screening['review_queue_consistent'] is True, 'Review queue inconsistent')
    require(len(aliases) == screening['entity_alias_flags'] and len(duplicates) == screening['transaction_duplicate_flags'], 'Screening count mismatch')
    counts = {str(k):int(v) for k,v in contexts.split.value_counts().items()}
    for row in split['split_distribution']:
        require(counts[row['split']] == row['contexts'], 'Split count mismatch')
    require(split['source_partition_feasible'] is True and split['total_detected_overlap'] == 0, 'Source split failed')
    selected = selection['selection_distribution']
    require(sum(selected.values()) == len(queue), 'Selection distribution mismatch')
    hard = selected['HARD_NEGATIVE_REVIEW_CANDIDATE']
    ordinary = selected['NEGATIVE_REVIEW_CANDIDATE']
    ratio = 100 * hard / (hard + ordinary) if hard + ordinary else None
    requirements = [dict(row) for row in previous['requirements']]
    updates = {
        'DATA-CONTEXT': (len(contexts), 'DRAFT_COUNT_MET' if len(contexts)>=500 else 'NOT_MET', 'Independence not fully verified.'),
        'DATA-CANDIDATE': (len(pool), 'DRAFT_COUNT_MET' if len(pool)>=2000 else 'NOT_MET', 'Recorded amount, not verified open balance.'),
        'DATA-LABEL': (0, 'NOT_MET', f'{len(queue)} pairs prepared for review, not verified.'),
        'DATA-TEST': (0, 'NOT_MET', f'{counts["draft_test"]} exploratory test contexts; not official.'),
        'DATA-HARD-NEGATIVE': (None, 'NOT_MEASURABLE', f'Proposed review negative ratio: {ratio:.4f}%; not verified.'),
        'DATA-GROUP-SPLIT': (split['context_components'], 'DRAFT_FEASIBLE', 'Nonempty source-first partitions; official approval pending.'),
        'DATA-LEAKAGE': (split['leakage_checks'] + generation['candidate_ledger_overlap_checks'], 'PARTIAL_CHECKS_PASSED', f'Zero recorded ID overlap; {len(aliases)} alias flags unresolved; semantic paraphrase audit incomplete.'),
        'DATA-MANIFEST': ('G1 evidence inventory', 'UPDATE_REQUIRED', 'Build and verify manifest including new evidence.')
    }
    for row in requirements:
        if row['requirement_id'] in updates:
            row['observed'], row['status'], row['note'] = updates[row['requirement_id']]
    summary = {**previous, 'scope':'WEEK_2_G1_READINESS', 'status':'DRAFT_PENDING_G0',
        'requirements':requirements, 'moteml':{'exploratory_contexts':len(contexts), 'candidate_objects':len(pool),
        'source_partition':split, 'coverage':coverage, 'draft_label_distribution':distribution,
        'draft_test_contexts':counts['draft_test'], 'review_preparation':selection, 'extended_leakage':screening,
        'hard_case_review':previous['moteml']['hard_case_review']},
        'verified_labels':{'positive':0,'negative':0,'hard_negative':0,'total':0,'hard_negative_percent':None},
        'checked_sha256':checked, 'official_test_contexts':0,'official_training_split':False,
        'requirements_satisfied':False,'approval':{'G0':'PENDING','G1':'NOT_COMPLETED'}}
    pd.DataFrame(requirements).to_csv(reports / 'g1_dataset_requirement_matrix.csv', index=False, encoding='utf-8-sig')
    (reports / 'g1_dataset_requirement_summary.json').write_text(json.dumps(summary, indent=4, allow_nan=False), encoding='utf-8')
    print(pd.DataFrame(requirements).to_string(index=False))
    print(json.dumps({'scope':summary['scope'],'checked_files':len(checked),'contexts':len(contexts),'candidates':len(pool),'review_pairs':len(queue),'alias_flags':len(aliases),'approval':summary['approval']}, indent=4))



# Final Week 2 review evidence; preserve the earlier G1 readiness snapshot.
def audit_final_review(root):
    import hashlib
    from collections import Counter

    root = root.resolve()
    base = root / "MoteML/splits/week2_source_partition"
    reports = root / "assessment_reports"
    previous = read_json(reports / "g1_dataset_requirement_summary.json")
    checked = {}

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def digest(path):
        path = path.resolve()
        require(path.is_relative_to(root), "Evidence path outside data root")
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        checked[path.relative_to(root).as_posix()] = value
        return value

    def verify(path, expected):
        require(digest(path) == expected, f"Checksum mismatch: {path}")

    def load(path):
        digest(path)
        return read_json(path)

    for name, expected in previous["checked_sha256"].items():
        verify(root / name, expected)
    source = base / "review_evidence"
    ambiguity = base / "ambiguity_review"
    independent = base / "independent_review"
    evidence = load(source / "source_evidence_summary.json")
    revised = load(ambiguity / "ambiguity_review_summary.json")
    plan = load(independent / "review_plan.json")
    pending = load(independent / "pending_review_audit.json")
    for report in (evidence, revised):
        for name, expected in report["input_sha256"].items():
            verify(root / "MoteML" / name.replace(chr(92), "/"), expected)
    for folder, report in ((ambiguity, revised), (independent, plan)):
        for name, expected in report["output_sha256"].items():
            verify(folder / name, expected)
    verify(ambiguity / "ambiguity_review_summary.json", plan["input_summary_sha256"])
    for key, name in (("reviewer1", "reviewer1_template.csv"),
                      ("reviewer2", "reviewer2_template.csv"), ("review_plan", "review_plan.json")):
        verify(independent / name, pending["input_sha256"][key])
    original = read_csv(source / "train_source_evidence.csv")
    queue = read_csv(ambiguity / "train_review_queue.csv")
    selection = read_csv(ambiguity / "train_selection_key.csv")
    raw = read_csv(ambiguity / "train_source_evidence.csv")
    held = read_csv(ambiguity / "held_ambiguity_queue.csv")
    primary = read_csv(independent / "reviewer1_template.csv")
    secondary = read_csv(independent / "reviewer2_template.csv")
    double_ids = read_csv(independent / "double_review_ids.csv")

    def ids(frame):
        require(not frame.candidate_id.eq("").any() and not frame.candidate_id.duplicated().any(), "Invalid candidate IDs")
        return set(frame.candidate_id)

    q = ids(queue)
    old = ids(original)
    h = ids(held)
    require(len(q) == len(old) == 5000 and q == ids(selection) == ids(raw) == ids(primary), "Review IDs mismatch")
    require(h <= old and not h & q and old - q == h, "Held IDs mismatch")
    require(len(h) == revised["held_unknown_pairs"] == revised["replacement_pairs"] == len(q-old), "Replacement count mismatch")
    require(ids(secondary) == ids(double_ids) <= q and len(secondary) == plan["double_review_pairs"] == 1000, "Double review mismatch")
    require(queue.split.eq("draft_train").all() and queue.review_status.eq("PENDING").all(), "Unexpected review state")
    for frame in (primary, secondary):
        require(frame[["reviewer_id", "relevance_label", "is_hard_negative", "review_note"]].eq("").all().all(), "Template is not blank")
    for frame in (selection, raw, primary, secondary):
        require(frame.candidate_id.map(queue.set_index("candidate_id").context_id).eq(frame.context_id).all(), "Context mismatch")
    distribution = dict(Counter(selection.draft_label_status))
    require(distribution == revised["revised_selection_distribution"], "Selection distribution mismatch")
    hard = distribution["HARD_NEGATIVE_REVIEW_CANDIDATE"]
    ordinary = distribution["NEGATIVE_REVIEW_CANDIDATE"]
    ratio = round(100 * hard / (hard + ordinary), 4)
    require(ratio == revised["proposed_hard_negative_percent"], "Hard negative ratio mismatch")
    require(all(pending[key] == 0 for key in ("primary_completed", "secondary_completed", "paired_completed", "verified_labels_generated", "official_test_contexts")), "Unexpected completed review; audit actual submissions separately")
    require(pending["relevance_agreement"]["cohen_kappa"] is None and pending["hard_negative_agreement"]["cohen_kappa"] is None, "Unexpected agreement")
    require(not pending["official_floor_verified"] and not revised["validation_test_resampled"], "Unexpected official state")
    requirements = [dict(row) for row in previous["requirements"]]
    updates = {
        "DATA-LABEL": (0, "NOT_MET", f"{len(q)} revised draft pairs; {len(h)} ambiguous pairs retained separately; no verified labels."),
        "DATA-HARD-NEGATIVE": (None, "NOT_MEASURABLE", f"Revised proposed ratio {ratio:.4f}%; actual review not completed."),
        "DATA-MANIFEST": ("Final review evidence inventory", "UPDATE_REQUIRED", "Append new evidence and verify checksums; earlier G1 audit retained.")
    }
    for row in requirements:
        if row["requirement_id"] in updates:
            row["observed"], row["status"], row["note"] = updates[row["requirement_id"]]
    summary = {**previous, "scope": "WEEK_2_FINAL_REVIEW_READINESS", "requirements": requirements,
               "final_review": {"source_evidence": evidence, "ambiguity": revised, "review_plan": plan, "pending_review_audit": pending},
               "checked_sha256": checked, "requirements_satisfied": False}
    outputs = [reports / "g1_final_requirement_matrix.csv", reports / "g1_final_requirement_summary.json"]
    require(not any(path.exists() for path in outputs), "Preserve existing final reports before rerun")
    pd.DataFrame(requirements).to_csv(outputs[0], index=False, encoding="utf-8-sig")
    outputs[1].write_text(json.dumps(summary, indent=4, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(pd.DataFrame(requirements).to_string(index=False))
    print(json.dumps({"scope": summary["scope"], "checked_files": len(checked), "review_pairs": len(q), "held_pairs": len(h), "proposed_hard_negative_percent": ratio, "double_review_prepared": len(secondary), "actual_reviews": 0, "approval": summary["approval"]}, indent=4))

def audit_supplemental(root):
    import hashlib
    from collections import Counter
    from itertools import combinations

    root = root.resolve()
    reports = root / 'assessment_reports'
    mote = root / 'MoteML'
    review = mote / 'splits/week2_source_partition/review_evidence'
    balt = root / 'Baltimore'
    evidence = balt / 'evidence'
    candidates = balt / 'candidate_preparation'
    cross = reports / 'cross_source_leakage'
    checked = {}

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def digest(path, expected=None):
        path = path.resolve()
        require(path.is_relative_to(root), 'Path outside data root')
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        require(expected is None or value == expected, f'Checksum mismatch: {path}')
        checked[path.relative_to(root).as_posix()] = value
        return value

    def load(path):
        digest(path)
        return read_json(path)

    def verify(folder, mapping):
        for name, expected in mapping.items():
            digest(folder / name.replace(chr(92), '/'), expected)

    previous = load(reports / 'g1_final_requirement_summary.json')
    require(previous['scope'] == 'WEEK_2_FINAL_REVIEW_READINESS' and previous['verified_labels']['total'] == 0 and previous['official_test_contexts'] == 0, 'Unexpected previous state')
    verify(root, previous['checked_sha256'])
    benchmark = load(review / 'G1_benchmark_labels_audit.json')
    require(benchmark['scope'] == 'BENCHMARK_EXACT_GROUP_ONLY_NOT_OFFICIAL', 'Unexpected benchmark scope')
    verify(mote, benchmark['input_sha256'])
    bp = review / 'G1_benchmark_labels_provisional.csv'
    ep = review / 'G1_benchmark_evidence_review.csv'
    digest(bp, benchmark['output_sha256'])
    digest(ep)
    labels = read_csv(bp)
    comparison = read_csv(ep)
    selection = read_csv(review.parent / 'ambiguity_review/train_selection_key.csv')
    for frame in (labels, comparison, selection):
        require(not frame.candidate_id.eq('').any() and not frame.candidate_id.duplicated().any(), 'Invalid benchmark IDs')
    keys = ['candidate_id', 'context_id']
    require(set(map(tuple, labels[keys].values)) == set(map(tuple, comparison[keys].values)) == set(map(tuple, selection[keys].values)), 'Benchmark pair mismatch')
    require(len(labels) == benchmark['pairs'] and labels.context_id.nunique() == benchmark['contexts'], 'Benchmark counts mismatch')
    require(labels.split.eq('draft_train').all() and labels.human_review_status.eq('PENDING').all(), 'Unexpected benchmark review state')
    require(labels[['official_relevance_label','official_hard_negative']].eq('').all().all() and comparison.official_label.eq('').all(), 'Unexpected official label')
    require(labels.benchmark_exact_group_label.isin(['0','1']).all(), 'Unexpected benchmark label')
    mapped = labels.source_evidence.map({'EXACT_HISTORICAL_REFERENCE':'1','DISJOINT_HISTORICAL_REFERENCE':'0'})
    require(mapped.eq(labels.benchmark_exact_group_label).all(), 'Benchmark label semantics mismatch')
    require(labels.candidate_id.map(comparison.set_index('candidate_id').benchmark_comparison).map({'EXACT':'EXACT_HISTORICAL_REFERENCE','DISJOINT':'DISJOINT_HISTORICAL_REFERENCE'}).eq(labels.source_evidence).all(), 'Benchmark evidence mismatch')
    require(dict(Counter(labels.benchmark_exact_group_label)) == benchmark['benchmark_labels'] and dict(Counter(labels.source_evidence)) == benchmark['recomputed_evidence'], 'Benchmark distribution mismatch')
    hard = int(labels.draft_hard_negative.eq('1').sum())
    negative = int(labels.benchmark_exact_group_label.eq('0').sum())
    require(labels.draft_hard_negative.isin(['0','1']).all() and not (labels.draft_hard_negative.eq('1') & labels.benchmark_exact_group_label.ne('0')).any(), 'Invalid hard review flag')
    require(hard == benchmark['draft_hard_negatives'] and abs(100*hard/negative-benchmark['draft_hard_negative_percent']) < 1e-8, 'Hard ratio mismatch')
    require(dict(Counter(labels.review_priority)) == benchmark['priority_counts'], 'Priority mismatch')
    be = load(evidence / 'baltimore_evidence_summary.json')
    bg = load(candidates / 'candidate_generation_summary.json')
    ba = load(candidates / 'candidate_coverage_summary.json')
    cs = load(cross / 'cross_source_leakage_summary.json')
    for folder, mapping in [(balt/'raw',be['input_sha256']), (evidence,be['output_sha256']), (evidence,bg['input_sha256']), (candidates,bg['output_sha256']), (balt,ba['input_sha256']), (candidates,ba['output_sha256']), (root,cs['input_sha256']), (cross,cs['output_sha256'])]:
        verify(folder, mapping)
    for report in (benchmark, be, bg, ba, cs):
        require(report['official_test_contexts'] == 0 and report['g0'] == 'PENDING' and report['g1'] == 'NOT_COMPLETED', 'Unexpected approval state')
    require(benchmark['official_labels'] == benchmark['human_reviews'] == be['official_labels'] == bg['official_labels'] == ba['verified_labels'] == 0, 'Unexpected official labels')
    require(be['screened_contexts'] == bg['total_contexts'] == ba['total_contexts'] == cs['source_context_counts']['Baltimore'], 'Baltimore context mismatch')
    require(bg['candidate_objects'] == ba['total_candidates'] == sum(ba['draft_label_distribution'].values()), 'Baltimore candidate mismatch')
    pool = read_csv(candidates / 'draft_candidate_pool.csv')
    audit = read_csv(candidates / 'draft_candidate_label_audit.csv')
    cov = read_csv(candidates / 'candidate_reference_coverage.csv')
    require(len(pool) == len(audit) == bg['candidate_objects'] and len(cov) == be['screened_contexts'], 'Baltimore row counts mismatch')
    require(not pool.candidate_id.duplicated().any() and not audit.candidate_id.duplicated().any() and not cov.context_id.duplicated().any(), 'Duplicate Baltimore IDs')
    require(set(map(tuple,pool[keys].values)) == set(map(tuple,audit[keys].values)), 'Baltimore pair mismatch')
    require(dict(Counter(audit.draft_label_status)) == ba['draft_label_distribution'] and audit.relevance_label.eq('').all(), 'Baltimore label mismatch')
    require(int(cov.reference_found.str.lower().eq('true').sum()) == ba['reference_found_contexts'], 'Baltimore coverage mismatch')
    expected_pairs = {frozenset(v) for v in combinations(cs['source_context_counts'],2)}
    actual_pairs = [frozenset((v['source_a'],v['source_b'])) for v in cs['comparisons']]
    require(len(actual_pairs) == cs['source_pairs'] == 3 and set(actual_pairs) == expected_pairs, 'Cross-source comparisons incomplete')
    require(len(read_csv(cross/'cross_source_comparisons.csv')) == 3 and len(read_csv(cross/'cross_source_transaction_review.csv')) == cs['total_review_flags'], 'Cross-source row mismatch')
    requirements = [dict(row) for row in previous['requirements']]
    updates = {
        'DATA-LABEL': (0,'NOT_MET',f'{len(labels)} exact-group benchmark pairs; not official accounting labels.'),
        'DATA-TEST': (0,'NOT_MET','Baltimore explored; no independent official test.'),
        'DATA-HARD-NEGATIVE': (None,'NOT_MEASURABLE',f'MoteML proposed {100*hard/negative:.4f}%; Baltimore proposed {ba["hard_negative_review_percent"]:.4f}%; unverified.'),
        'DATA-LEAKAGE': ('Within-source checks plus 3 source pairs','PARTIAL_CHECKS_PASSED' if cs['total_review_flags']==0 else 'REVIEW_REQUIRED','Amount/date screening only; entity, invoice, currency and semantic identity unverified.'),
        'DATA-LICENSE': ('Pending dataset-specific verification','NOT_VERIFIED','Baltimore source rights remain pending; existing source limitations retained.'),
        'DATA-MANIFEST': ('Supplemental inventory','UPDATE_REQUIRED','Append to v0.5 and verify all hashes.')
    }
    for row in requirements:
        if row['requirement_id'] in updates:
            row['observed'],row['status'],row['note'] = updates[row['requirement_id']]
    summary = {**previous, 'scope':'WEEK_2_SUPPLEMENTAL_G1_READINESS', 'sources':['BenchRec','MoteML','Baltimore'], 'requirements':requirements, 'checked_sha256':checked, 'supplemental_evidence':{'moteml_benchmark':benchmark,'baltimore_evidence':be,'baltimore_generation':bg,'baltimore_audit':ba,'cross_source_screening':cs}, 'requirements_satisfied':False, 'approval':{'G0':'PENDING','G1':'NOT_COMPLETED'}}
    matrix = reports / 'g1_supplemental_requirement_matrix.csv'
    output = reports / 'g1_supplemental_requirement_summary.json'
    pd.DataFrame(requirements).to_csv(matrix,index=False,encoding='utf-8-sig')
    output.write_text(json.dumps(summary,indent=4,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'scope':summary['scope'],'checked_files':len(checked),'benchmark_pairs':len(labels),'baltimore_contexts':be['screened_contexts'],'baltimore_candidates':len(pool),'cross_source_flags':cs['total_review_flags'],'official_labels':0,'official_test_contexts':0,'approval':summary['approval']},indent=4))


# Audit the historical benchmark scope separately from official G1.
import csv
import json
import hashlib
from pathlib import Path
from collections import Counter


def audit_benchmark_scope(data_root):
    p = Path(data_root) / "MoteML/splits/week2_source_partition"
    def rows(name):
        with (p / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    def require(condition, message):
        if not condition:
            raise ValueError(message)
    contexts = rows("context_assignments.csv")
    ledger = rows("ledger_assignments.csv")
    pool = rows("candidates/draft_candidate_pool.csv")
    labels = rows("review_evidence/G1_benchmark_labels_provisional.csv")
    report = json.loads((Path(data_root)/"assessment_reports/G1_full_benchmark_recomputation.json").read_text(encoding="utf-8-sig"))
    c = {r["context_id"]:r["split"] for r in contexts}
    l = {r["ledger_id"]:r["split"] for r in ledger}
    require(len(c)==len(contexts) and len(l)==len(ledger), "Duplicate assignment")
    entities = {}
    for r in contexts + ledger:
        entities.setdefault(r["entity_group"],set()).add(r["split"])
    require(all(len(v)==1 for v in entities.values()), "Entity crosses split")
    pairs = {r["candidate_id"]:r for r in pool}
    require(len(pairs)==len(pool), "Duplicate candidate ID")
    for r in pool:
        require(c[r["context_id"]]==r["split"] and all(l[x]==r["split"] for x in json.loads(r["ledger_ids"])), "Candidate crosses split")
    require(len({r["candidate_id"] for r in labels})==len(labels), "Duplicate label ID")
    for r in labels:
        q=pairs[r["candidate_id"]]
        require(q["context_id"]==r["context_id"] and q["split"]==r["split"]=="draft_train", "Label assignment mismatch")
        require(r["benchmark_exact_group_label"] in ("0","1"), "Nonbinary benchmark label")
        require(r["source_evidence"] == ("EXACT_HISTORICAL_REFERENCE" if r["benchmark_exact_group_label"]=="1" else "DISJOINT_HISTORICAL_REFERENCE"), "Label evidence mismatch")
        require(r["draft_hard_negative"] in ("0","1") and not (r["benchmark_exact_group_label"]=="1" and r["draft_hard_negative"]=="1"), "Hard label mismatch")
    counts=Counter(r["benchmark_exact_group_label"] for r in labels)
    hard=sum(int(r["draft_hard_negative"]) for r in labels)
    splits=dict(Counter(c.values()))
    test=report["splits"]["draft_test"]
    files={"pool":"candidates/draft_candidate_pool.csv","provisional":"review_evidence/G1_benchmark_labels_provisional.csv"}
    for key, name in files.items():
        require(hashlib.sha256((p/name).read_bytes()).hexdigest()==report["input_sha256"][key], "Recomputation checksum mismatch")
    checks={"contexts":len(c)>=500,"candidate_objects":len(l)>=2000,"labeled_pairs":len(labels)>=5000,"benchmark_test_contexts":splits.get("draft_test",0)>=100,"draft_hard_negative_ratio":counts["0"]>0 and hard/counts["0"]>=.3,"literal_group_partition":True}
    require(all(checks.values()), "Benchmark numeric or partition floor failed")
    return {"scope":"HISTORICAL_BENCHMARK_TECHNICAL_READINESS", "technical_checks":checks,"benchmark_technical_status":"PASS", "contexts":len(c),"ledger_objects":len(l),"candidate_pairs":len(pool),"labels":dict(counts),"hard_negatives_proposed":hard,"hard_negative_percent_proposed":100*hard/counts["0"],"splits":splits,"test_reference_found":test["reference_found_contexts"],"test_previously_explored":True,"leader_scope_status":"AGREED_AS_REPORTED_BY_STUDENT_WRITTEN_EVIDENCE_NOT_INSPECTED","human_independent_reviews":0,"official_labels":0,"official_test_contexts":0,"g0":"PENDING","g1":"NOT_COMPLETED","limitations":["No-match not verified", "Open balance/currency/cutoff not verified", "Semantic alias review incomplete", "Benchmark test not untouched", "Written scope approval and gate acceptance not inspected"]}



def benchmark_scope_cli():

    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--data-root",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=audit_benchmark_scope(args.data_root)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__ == "__main__":
    import sys
    if "--benchmark-scope" in sys.argv:
        sys.argv.remove("--benchmark-scope")
        benchmark_scope_cli()
        sys.exit(0)

    import sys
    if "--supplemental" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--supplemental", action="store_true")
        parser.add_argument("--data-root", required=True, type=Path)
        audit_supplemental(parser.parse_args().data_root)
    elif "--final-review" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--final-review", action="store_true")
        parser.add_argument("--data-root", required=True, type=Path)
        audit_final_review(parser.parse_args().data_root)
    elif "--g1" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--g1", action="store_true")
        parser.add_argument("--data-root", required=True, type=Path)
        audit_g1(parser.parse_args().data_root)
    elif "--week2" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--week2", action="store_true")
        parser.add_argument("--data-root", required=True, type=Path)
        audit_week2(parser.parse_args().data_root)
    else:
        main()
