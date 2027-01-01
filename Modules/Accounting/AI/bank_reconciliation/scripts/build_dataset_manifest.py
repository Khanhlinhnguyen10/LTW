
import argparse
import hashlib
import json
import platform

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]

DEFAULT_MANIFEST = (
    PROJECT_DIR.parent
    / "data"
    / "manifest_bank_reconciliation.json"
)

REGIONS = ["baton-rouge", "urbana"]

MOTEML_TABLES = [
    "payments.csv",
    "payments_bank.csv",
    "open_invoices.csv",
    "answer_key.csv"
]


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def count_csv_rows(path):

    total = 0

    for chunk in pd.read_csv(
        path,
        dtype=str,
        chunksize=50000,
        low_memory=False
    ):
        total += len(chunk)

    return total


def describe_file(data_root, relative_path, stage):

    path = data_root / relative_path

    if not path.is_file():
        raise FileNotFoundError(
            f"Missing required file: {path}"
        )

    size = path.stat().st_size

    if size == 0:
        raise ValueError(
            f"Empty file: {path}"
        )

    result = {
        "path": relative_path.as_posix(),
        "stage": stage,
        "size_bytes": size,
        "sha256": sha256_file(path)
    }

    if path.suffix.lower() == ".csv":

        result["rows"] = count_csv_rows(path)

    print(
        f"[OK] {relative_path.as_posix()}"
    )

    return result


def build_benchrec_inventory(data_root):

    files = []

    raw_files = [
        "BenchRec_cash_v1.0_train.csv",
        "BenchRec_cash_v1.0_eval.csv",
        "BenchRec_cash_v1.0_solution.csv"
    ]

    processed_files = [
        "benchrec_train_cleaned.csv",
        "benchrec_eval_cleaned.csv",
        "benchrec_solution_cleaned.csv"
    ]

    transformed_files = [
        "benchrec_train_side_a.csv",
        "benchrec_train_side_b.csv",
        "benchrec_train_references.csv",
        "ground_truth_audit.csv"
    ]

    inventory = {
        "raw": raw_files,
        "processed": processed_files,
        "transformed": transformed_files,
        "reports": [
            "cleaning_report.csv",
            "transformation_missing_report.csv"
        ]
    }

    for stage, names in inventory.items():

        for name in names:

            relative_path = (
                Path("BenchRec")
                / stage
                / name
            )

            files.append(
                describe_file(
                    data_root,
                    relative_path,
                    stage
                )
            )

    return files


def build_moteml_inventory(data_root):

    files = []

    files.append(
        describe_file(
            data_root,
            Path("MoteML/raw/README.md"),
            "source_documentation"
        )
    )

    for region in REGIONS:

        for name in MOTEML_TABLES:

            for stage in ["raw", "processed"]:

                relative_path = (
                    Path("MoteML")
                    / stage
                    / region
                    / name
                )

                files.append(
                    describe_file(
                        data_root,
                        relative_path,
                        stage
                    )
                )

        files.append(
            describe_file(
                data_root,
                Path("MoteML/raw")
                / region
                / "SOURCE.txt",
                "source_documentation"
            )
        )

    inventory = {
        "transformed": [
            "bank_transactions.csv",
            "ledger_invoices.csv",
            "payment_references.csv",
            "matching_references.csv",
            "ground_truth_audit.csv"
        ],
        "reports": [
            "cleaning_report.csv",
            "reference_status_report.csv",
            "transformation_report.csv"
        ],
        "splits": [
            "draft_split_assignments.csv",
            "excluded_contexts.csv",
            "split_summary.csv",
            "leakage_report.csv",
            "split_metadata.json"
        ]
    }

    for stage, names in inventory.items():

        for name in names:

            files.append(
                describe_file(
                    data_root,
                    Path("MoteML")
                    / stage
                    / name,
                    stage
                )
            )

    return files


def read_json(path):

    with path.open(
        "r", encoding="utf-8-sig"
    ) as file:

        return json.load(file)


def read_csv_records(path):

    df = pd.read_csv(path)

    return json.loads(
        df.to_json(orient="records")
    )


def build_manifest(data_root):

    print("=" * 65)
    print("DATASET MANIFEST AND SHA-256")
    print("=" * 65)

    print("\nBENCHREC FILE INVENTORY")

    benchrec_files = (
        build_benchrec_inventory(data_root)
    )

    print("\nMOTEML FILE INVENTORY")

    moteml_files = (
        build_moteml_inventory(data_root)
    )

    print("\nASSESSMENT REPORT INVENTORY")

    assessment_files = []

    for name in [
        "data_feasibility_report.json",
        "reference_distribution.csv"
    ]:

        assessment_files.append(
            describe_file(
                data_root,
                Path("assessment_reports") / name,
                "assessment"
            )
        )

    benchrec_cleaning = read_csv_records(
        data_root
        / "BenchRec/reports/cleaning_report.csv"
    )

    moteml_cleaning = read_csv_records(
        data_root
        / "MoteML/reports/cleaning_report.csv"
    )

    reference_distribution = read_csv_records(
        data_root
        / "assessment_reports"
        / "reference_distribution.csv"
    )

    split_base = data_root / "MoteML/splits"

    split_metadata = read_json(
        split_base / "split_metadata.json"
    )

    split_summary = read_csv_records(
        split_base / "split_summary.csv"
    )

    leakage_report = read_csv_records(
        split_base / "leakage_report.csv"
    )

    manifest = {
        "manifest_version": "0.1",
        "schema_version": "0.1",
        "module": "Accounting",
        "task_id": "ACC-AI-01",
        "main_flow": "ACC-MF-06",
        "acceptance_criteria": "ACC-AC-06",
        "task_name": "Bank Reconciliation Ranking",
        "owner": "Member 4",
        "reporting_period": "Week 1",
        "created_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "status": "DRAFT_PENDING_G0",

        "environment": {
            "python_version": platform.python_version(),
            "pandas_version": pd.__version__,
            "operating_system": platform.system()
        },

        "storage_policy": {
            "raw_data_outside_repository": True,
            "processed_data_outside_repository": True,
            "split_ids_outside_repository": True,
            "checksum_algorithm": "SHA-256"
        },

        "sources": [
            {
                "name": "BenchRec",
                "role": "primary",
                "version": "Cash v1.0",
                "url": (
                    "https://www.kaggle.com/datasets/"
                    "benchmarkteam/"
                    "benchrec-real-world-cash-"
                    "reconciliation-dataset"
                ),
                "license_under_review": "CC BY 4.0",
                "license_url": (
                    "https://creativecommons.org/"
                    "licenses/by/4.0/"
                ),
                "license_verified": False,
                "download_date": None,
                "observation_period": None,
                "business_role_mapping_verified": False,
                "official_split_status": "NOT_CREATED",
                "files": benchrec_files
            },
            {
                "name": "MoteML",
                "role": "supplementary",
                "version": "Not pinned",
                "url": (
                    "https://huggingface.co/datasets/"
                    "moteml/match-payment-bench"
                ),
                "declared_license": (
                    "public-domain-and-cc-by"
                ),
                "license_verified": False,
                "source_collection_date": "2026-12-08",
                "download_date": None,
                "observation_period": None,
                "bank_data_origin": "RECONSTRUCTED",
                "official_split_status": "NOT_CREATED",
                "files": moteml_files
            }
        ],

        "cleaning_results": {
            "BenchRec": benchrec_cleaning,
            "MoteML": moteml_cleaning
        },

        "reference_distribution": (
            reference_distribution
        ),

        "verified_label_distribution": {
            "positive": 0,
            "negative": 0,
            "hard_negative": 0,
            "verified_no_match_contexts": None,
            "status": "PENDING_VERIFICATION"
        },

        "draft_group_split": {
            "source": "MoteML",
            "metadata": split_metadata,
            "distribution": split_summary,
            "leakage_checks": leakage_report
        },

        "dataset_requirements": {
            "minimum_contexts": 500,
            "minimum_candidates": 2000,
            "minimum_labeled_pairs": 5000,
            "minimum_test_contexts": 100,
            "minimum_hard_negative_ratio": 0.30,
            "verified_contexts": None,
            "verified_candidates": None,
            "verified_labeled_pairs": 0,
            "verified_test_contexts": None,
            "verified_hard_negative_ratio": None,
            "requirements_satisfied": False
        },

        "assessment_files": assessment_files,

        "remaining_issues": [
            "Confirm source licenses",
            "Confirm BenchRec side A/B roles",
            "Resolve ambiguous allocation references",
            "Confirm historical open ledger balances",
            "Confirm snapshot cutoff and label horizon",
            "Confirm MoteML currency",
            "Verify no-match and cold-start contexts",
            "Verify required hard cases",
            "Build official candidate groups",
            "Verify positive and negative labels",
            "Complete entity and document leakage checks",
            "Approve official group split"
        ],

        "approval": {
            "G0": "PENDING",
            "G1": "NOT_COMPLETED",
            "reviewer": "Accounting Leader",
            "approved_at": None
        }
    }

    return manifest


def verify_manifest_files(manifest, data_root):

    entries = []

    for source in manifest["sources"]:
        entries.extend(source["files"])

    entries.extend(
        manifest["assessment_files"]
    )

    failures = []

    for entry in entries:

        path = data_root / entry["path"]

        if not path.is_file():

            failures.append({
                "path": entry["path"],
                "reason": "MISSING_FILE"
            })

            continue

        if sha256_file(path) != entry["sha256"]:

            failures.append({
                "path": entry["path"],
                "reason": "CHECKSUM_MISMATCH"
            })

    return {
        "checked_files": len(entries),
        "passed": len(failures) == 0,
        "failures": failures
    }


# BS8_MANIFEST_EXTENSION_BEGIN

# Preserve the original manifest generation logic.
_build_manifest_v01 = build_manifest


def build_manifest(data_root):

    from datetime import datetime, timezone
    from pathlib import Path

    data_root = Path(data_root)

    manifest = _build_manifest_v01(data_root)

    supplementary_files = {

        "BenchRec": [

            # Allocation decoding
            (
                "transformed/decoded_allocation_references.csv",
                "allocation_decoding"
            ),
            (
                "reports/allocation_decoding_report.csv",
                "allocation_decoding"
            ),

            # Business rule audit V1
            (
                "transformed/business_rule_audit.csv",
                "business_rule_audit_v1"
            ),
            (
                "reports/business_rule_audit_summary.json",
                "business_rule_audit_v1"
            ),

            # Amount diagnostics
            (
                "reports/amount_diagnostic_report.json",
                "amount_diagnostics"
            ),

            # Business rule audit V2
            (
                "transformed/business_rule_audit_v2.csv",
                "business_rule_audit_v2"
            ),
            (
                "reports/business_rule_audit_v2_summary.json",
                "business_rule_audit_v2"
            ),

            # Context preparation
            (
                "candidate_preparation/draft_contexts.csv",
                "draft_context_preparation"
            ),
            (
                "candidate_preparation/draft_context_references.csv",
                "draft_context_preparation"
            ),
            (
                "reports/context_preparation_summary.json",
                "draft_context_preparation"
            ),

            # Candidate generation V1
            (
                "candidate_preparation/draft_candidate_pool.csv",
                "candidate_generation_v1"
            ),
            (
                "candidate_preparation/candidate_context_statistics.csv",
                "candidate_generation_v1"
            ),
            (
                "reports/candidate_generation_summary.json",
                "candidate_generation_v1"
            ),

            # Candidate coverage V1
            (
                "candidate_preparation/draft_candidate_label_audit.csv",
                "candidate_coverage_v1"
            ),
            (
                "candidate_preparation/candidate_reference_coverage.csv",
                "candidate_coverage_v1"
            ),
            (
                "reports/candidate_coverage_summary.json",
                "candidate_coverage_v1"
            ),

            # Group candidate diagnostics
            (
                "candidate_preparation/group_candidate_miss_audit.csv",
                "group_candidate_diagnostics"
            ),
            (
                "reports/group_candidate_miss_summary.json",
                "group_candidate_diagnostics"
            ),

            # Candidate generation V2
            (
                "candidate_preparation/draft_candidate_pool_v2.csv",
                "candidate_generation_v2"
            ),
            (
                "candidate_preparation/candidate_context_statistics_v2.csv",
                "candidate_generation_v2"
            ),
            (
                "reports/candidate_generation_v2_summary.json",
                "candidate_generation_v2"
            ),

            # Candidate coverage V2
            (
                "candidate_preparation/draft_candidate_label_audit_v2.csv",
                "candidate_coverage_v2"
            ),
            (
                "candidate_preparation/candidate_reference_coverage_v2.csv",
                "candidate_coverage_v2"
            ),
            (
                "reports/candidate_coverage_v2_summary.json",
                "candidate_coverage_v2"
            ),

            # Split group feasibility
            (
                "splits/draft_context_component_groups.csv",
                "split_group_feasibility"
            ),
            (
                "reports/split_group_feasibility_summary.json",
                "split_group_feasibility"
            ),

            # BenchRec draft group split
            (
                "splits/draft_split_assignments.csv",
                "draft_group_split"
            ),
            (
                "splits/draft_candidate_split_assignments.csv",
                "draft_group_split"
            ),
            (
                "splits/split_summary.csv",
                "draft_group_split"
            ),
            (
                "splits/leakage_report.csv",
                "draft_group_split"
            ),
            (
                "splits/split_metadata.json",
                "draft_group_split"
            )
        ],

        "assessment_reports": [

            (
                "hard_case_evidence_matrix.csv",
                "hard_case_audit"
            ),
            (
                "hard_case_audit_summary.json",
                "hard_case_audit"
            ),
            (
                "dataset_requirement_matrix.csv",
                "dataset_requirement_audit"
            ),
            (
                "dataset_requirement_summary.json",
                "dataset_requirement_audit"
            )
        ]
    }

    source_map = {
        source["name"]: source
        for source in manifest["sources"]
    }

    if set(source_map) != {"BenchRec", "MoteML"}:
        raise ValueError(
            "Unexpected dataset source inventory."
        )

    existing_entries = [
        entry
        for source in manifest["sources"]
        for entry in source["files"]
    ] + manifest["assessment_files"]

    existing_paths = [
        entry["path"]
        for entry in existing_entries
    ]

    if len(existing_paths) != 46:
        raise ValueError(
            "Expected 46 original evidence files."
        )

    if len(set(existing_paths)) != 46:
        raise ValueError(
            "Duplicate original evidence paths."
        )

    known_paths = set(existing_paths)

    added_files = 0

    # Add only explicitly approved inventory paths.

    for source_name, entries in supplementary_files.items():

        for relative, stage in entries:

            relative_path = Path(
                source_name
            ) / relative

            normalized_path = relative_path.as_posix()

            if normalized_path in known_paths:
                raise ValueError(
                    "Duplicate evidence path: "
                    + normalized_path
                )

            full_path = data_root / relative_path

            if not full_path.is_file():
                raise FileNotFoundError(full_path)

            if full_path.stat().st_size <= 0:
                raise ValueError(
                    "Empty evidence file: "
                    + normalized_path
                )

            description = describe_file(
                data_root,
                relative_path,
                stage
            )

            if source_name == "assessment_reports":

                manifest["assessment_files"].append(
                    description
                )

            else:

                source_map[source_name]["files"].append(
                    description
                )

            known_paths.add(normalized_path)
            added_files += 1

    if added_files != 35:
        raise ValueError(
            f"Expected 35 supplementary files; got {added_files}."
        )

    # Read supplementary evidence directly.

    bench = data_root / "BenchRec"
    mote = data_root / "MoteML"
    assessment = data_root / "assessment_reports"

    requirements = read_json(
        assessment / "dataset_requirement_summary.json"
    )

    generation_v1 = read_json(
        bench / "reports"
        / "candidate_generation_summary.json"
    )

    generation_v2 = read_json(
        bench / "reports"
        / "candidate_generation_v2_summary.json"
    )

    coverage_v1 = read_json(
        bench / "reports"
        / "candidate_coverage_summary.json"
    )

    coverage_v2 = read_json(
        bench / "reports"
        / "candidate_coverage_v2_summary.json"
    )

    rule_audit_v1 = read_json(
        bench / "reports"
        / "business_rule_audit_summary.json"
    )

    rule_audit_v2 = read_json(
        bench / "reports"
        / "business_rule_audit_v2_summary.json"
    )

    context_summary = read_json(
        bench / "reports"
        / "context_preparation_summary.json"
    )

    hard_cases = read_json(
        assessment / "hard_case_audit_summary.json"
    )

    bench_split_metadata = read_json(
        bench / "splits"
        / "split_metadata.json"
    )

    mote_split_metadata = read_json(
        mote / "splits"
        / "split_metadata.json"
    )

    split_components = read_json(
        bench / "reports"
        / "split_group_feasibility_summary.json"
    )

    bench_split_distribution = read_csv_records(
        bench / "splits"
        / "split_summary.csv"
    )

    mote_split_distribution = read_csv_records(
        mote / "splits"
        / "split_summary.csv"
    )

    bench_leakage = read_csv_records(
        bench / "splits"
        / "leakage_report.csv"
    )

    mote_leakage = read_csv_records(
        mote / "splits"
        / "leakage_report.csv"
    )

    # Validate the expected Week 1 state.

    bench_audit = requirements["benchrec"]
    mote_audit = requirements["moteml"]
    verified = requirements["verified_labels"]

    if bench_audit["exploratory_contexts"] != 1000:
        raise ValueError(
            "Unexpected exploratory context count."
        )

    if bench_audit["candidate_objects"] != 30000:
        raise ValueError(
            "Unexpected candidate count."
        )

    if mote_audit["eligible_draft_contexts"] != 2485:
        raise ValueError(
            "Unexpected MoteML context count."
        )

    if verified["total"] != 0:
        raise ValueError(
            "Verified label state has changed."
        )

    if requirements["official_test_contexts"] != 0:
        raise ValueError(
            "Official test state has changed."
        )

    if (
        bench_audit["leakage"]["checks"] != 21
        or mote_audit["leakage"]["checks"] != 9
        or not bench_audit["leakage"]["passed"]
        or not mote_audit["leakage"]["passed"]
        or bench_audit["leakage"]["total_overlap"] != 0
        or mote_audit["leakage"]["total_overlap"] != 0
    ):
        raise ValueError(
            "Unexpected leakage audit state."
        )

    # Update manifest metadata.

    manifest["manifest_version"] = "0.2"

    manifest["updated_at_utc"] = datetime.now(
        timezone.utc
    ).isoformat()

    manifest["status"] = "DRAFT_PENDING_G0"

    manifest["storage_policy"].update({
        "candidate_pools_outside_repository": True,
        "label_audits_outside_repository": True,
        "supplementary_evidence_outside_repository": True,
        "inventory_policy": "EXPLICIT_ALLOWLIST"
    })

    # Preserve the two original source declarations.

    source_map["BenchRec"].update({
        "official_split_status": "NOT_CREATED",
        "draft_split_status": "DRAFT_COMPLETED",
        "business_role_mapping_verified": False,
        "license_verified": False,
        "exploratory_contexts": 1000,
        "exploratory_candidate_objects": 30000
    })

    source_map["MoteML"].update({
        "official_split_status": "NOT_CREATED",
        "draft_split_status": "DRAFT_COMPLETED",
        "license_verified": False,
        "eligible_draft_contexts": 2485,
        "candidate_pool_created": False
    })

    # Keep the original reference distribution.
    # Add the newer allocation and candidate audits.

    manifest["allocation_decoding"] = (
        read_csv_records(
            bench / "reports"
            / "allocation_decoding_report.csv"
        )
    )

    manifest["business_rule_audit"] = {
        "v1": rule_audit_v1,
        "v2": rule_audit_v2,
        "current_version": "V2",
        "amount_rule_status": "EMPIRICAL_PROVISIONAL",
        "open_balance_verified": False,
        "official_cutoff_verified": False
    }

    manifest["context_preparation"] = {
        "summary": context_summary,
        "sample_type": "REFERENCE_CONDITIONED",
        "independent_test_eligible": False
    }

    manifest["candidate_generation"] = {
        "v1": generation_v1,
        "v2": generation_v2,
        "current_exploratory_version": "V2",
        "official_candidate_pool": False
    }

    manifest["candidate_coverage"] = {
        "v1": coverage_v1,
        "v2": coverage_v2,
        "evaluation_scope": "DEVELOPMENT_SAMPLE",
        "model_evaluation": False,
        "official_baseline_evaluation": False
    }

    manifest["draft_label_distribution"] = (
        bench_audit["draft_label_distribution"]
    )

    manifest["verified_label_distribution"].update({
        "positive": verified["positive"],
        "negative": verified["negative"],
        "hard_negative": verified["hard_negative"],
        "total": verified["total"],
        "verified_no_match_contexts": (
            hard_cases["verified_no_match_contexts"]
        ),
        "hard_negative_percent": (
            verified["hard_negative_percent"]
        ),
        "status": "NOT_VERIFIED"
    })

    # Preserve the original MoteML split structure
    # for compatibility with the Week 1 report.

    manifest["draft_group_split"].update({

        "source": "MoteML",

        "official_training_split": False,

        "BenchRec": {
            "metadata": bench_split_metadata,
            "distribution": bench_split_distribution,
            "leakage_checks": bench_leakage,
            "component_feasibility": split_components
        },

        "MoteML": {
            "metadata": mote_split_metadata,
            "distribution": mote_split_distribution,
            "leakage_checks": mote_leakage
        },

        "combined_leakage_summary": {
            "checks": 30,
            "total_overlap": 0,
            "all_recorded_checks_passed": True,
            "complete_leakage_audit": False
        }
    })

    manifest["hard_case_audit"] = {
        "summary": hard_cases,
        "matrix": read_csv_records(
            assessment
            / "hard_case_evidence_matrix.csv"
        ),
        "all_required_hard_cases_verified": False
    }

    # Separate exploratory quantities
    # from verified dataset requirements.

    manifest["dataset_requirements"].update({

        "exploratory_contexts": 1000,

        "exploratory_candidate_objects": 30000,

        "moteml_eligible_draft_contexts": 2485,

        "benchrec_draft_test_contexts": 150,

        "moteml_draft_test_contexts": 373,

        "verified_contexts": None,

        "verified_candidates": None,

        "verified_labeled_pairs": 0,

        "verified_test_contexts": 0,

        "verified_hard_negative_ratio": None,

        "requirements_satisfied": False
    })

    manifest["dataset_requirement_audit"] = requirements

    additional_issues = [

        "BenchRec exploratory sample is reference-conditioned.",

        "Exploratory BenchRec partitions are not independent final test sets.",

        "V2 candidate coverage for one-to-many remains limited.",

        "Open ledger balances and prior allocations are unverified.",

        "Amount sign convention remains provisional.",

        "Entity aliases and near-duplicate text require further review.",

        "MoteML candidate ledger leakage cannot yet be assessed.",

        "Draft candidate labels require business verification.",

        "Verified hard negative ratio is not measurable.",

        "No verified no-match contexts are available.",

        "Source-specific usage rights remain pending."
    ]

    manifest["remaining_issues"] = list(
        dict.fromkeys(
            manifest["remaining_issues"]
            + additional_issues
        )
    )

    manifest["approval"].update({
        "G0": "PENDING",
        "G1": "NOT_COMPLETED",
        "approved_at": None
    })

    manifest["inventory_summary"] = {
        "original_files": 46,
        "supplementary_files": added_files,
        "total_files": len(known_paths),
        "dataset_sources": 2,
        "by_source": {
            name: len(source["files"])
            for name, source in source_map.items()
        },
        "assessment_files": len(
            manifest["assessment_files"]
        )
    }

    manifest["week1_scope"] = {
        "data_preparation": True,
        "exploratory_candidate_generation": True,
        "draft_group_split": True,
        "model_training_performed": False,
        "official_baseline_performed": False,
        "model_inference_performed": False,
        "api_implemented": False,
        "integration_performed": False
    }

    if len(known_paths) != 81:
        raise ValueError(
            "Unexpected final evidence inventory."
        )

    # Recheck all original and supplementary evidence.

    verification = verify_manifest_files(
        manifest,
        data_root
    )

    if (
        not verification["passed"]
        or verification["checked_files"] != 81
    ):
        raise ValueError(
            "Extended checksum verification failed: "
            + str(verification)
        )

    manifest["checksum_verification"] = verification

    print("\nEXTENDED MANIFEST INVENTORY")
    print("Original evidence files: 46")
    print("Supplementary evidence files: 35")
    print("Total evidence files: 81")
    print("Dataset sources: 2")
    print("Manifest version: 0.2")
    print("Checksum verification: PASSED")

    return manifest


# BS8_MANIFEST_EXTENSION_END



# Week 2 extends the explicit Week 1 inventory without replacing its evidence.
def build_week2_manifest(data_root):
    manifest = build_manifest(data_root)
    mote = next(s for s in manifest["sources"] if s["name"] == "MoteML")
    paths = [
        "reports/payment_history_audit.json",
        "reports/context_preparation_summary.json",
        "reports/candidate_generation_summary.json",
        "reports/candidate_coverage_summary.json",
        "candidate_preparation/draft_contexts.csv",
        "candidate_preparation/draft_candidate_pool.csv",
        "candidate_preparation/candidate_context_statistics.csv",
        "candidate_preparation/draft_candidate_label_audit.csv",
        "candidate_preparation/candidate_reference_coverage.csv",
        "splits/week2_strict/context_assignments.csv",
        "splits/week2_strict/candidate_assignments.csv",
        "splits/week2_strict/split_summary.csv",
        "splits/week2_strict/leakage_report.csv",
        "splits/week2_strict/split_metadata.json"
    ]
    for path in paths:
        mote["files"].append(describe_file(data_root, Path("MoteML") / path, "week2_evidence"))
    for name in ["week2_business_fixtures.csv", "week2_hard_case_summary.json", "week2_dataset_requirement_matrix.csv", "week2_dataset_requirement_summary.json"]:
        manifest["assessment_files"].append(describe_file(data_root, Path("assessment_reports") / name, "week2_evidence"))
    audit = read_json(data_root / "assessment_reports/week2_dataset_requirement_summary.json")
    evidence = audit["moteml"]
    manifest["manifest_version"] = "0.3"
    manifest["reporting_period"] = "Week 2"
    manifest["week2_dataset_requirement_audit"] = audit
    manifest["week2_scope"] = {"model_training_performed": False, "official_training_split": False, "strict_split_feasible": evidence["strict_split"]["target_split_feasible_by_greedy_assignment"]}
    mote.update({"candidate_pool_created": True, "draft_split_status": "STRICT_SPLIT_BLOCKED" if not evidence["strict_split"]["all_partitions_nonempty"] else "DRAFT_ONLY", "exploratory_contexts": evidence["exploratory_contexts"], "exploratory_candidate_objects": evidence["candidate_objects"]})
    manifest["dataset_requirements"].update({"moteml_exploratory_contexts": evidence["exploratory_contexts"], "moteml_exploratory_candidate_objects": evidence["candidate_objects"], "moteml_draft_test_contexts": evidence["draft_test_contexts"]})
    manifest["remaining_issues"] = [x for x in manifest["remaining_issues"] if x != "MoteML candidate ledger leakage cannot yet be assessed."]
    manifest["remaining_issues"].append("MoteML strict candidate-ledger grouping prevents a usable independent split in the current pool.")
    manifest["storage_policy"]["raw_data_outside_repository"] = False
    manifest["storage_policy"]["raw_data_note"] = "Local dataset inventory; original raw CSV copies also exist in the personal branch."
    entries = [e for s in manifest["sources"] for e in s["files"]] + manifest["assessment_files"]
    if len({e["path"] for e in entries}) != len(entries):
        raise ValueError("Duplicate inventory paths")
    manifest["inventory_summary"].update({"week2_additional_files": len(paths) + 4, "total_files": len(entries), "by_source": {s["name"]: len(s["files"]) for s in manifest["sources"]}, "assessment_files": len(manifest["assessment_files"])})
    return manifest



# Week 2 G1 readiness: retain the verified v0.3 inventory and append evidence.
def build_g1_manifest(data_root, previous):
    if previous.get("manifest_version") != "0.3":
        raise ValueError("Use the existing v0.3 manifest as the input baseline.")
    old_entries = [e for source in previous["sources"] for e in source["files"]] + previous["assessment_files"]
    known = {e["path"] for e in old_entries}
    if len(old_entries) != 99 or len(known) != 99:
        raise ValueError("Expected 99 unique v0.3 evidence files.")
    verification = verify_manifest_files(previous, data_root)
    if not verification["passed"]:
        raise ValueError(f"Previous manifest verification failed: {verification}")
    manifest = previous
    mote = next(source for source in manifest["sources"] if source["name"] == "MoteML")
    base = Path("MoteML/splits/week2_source_partition")
    groups = {
        "": ["context_assignments.csv", "ledger_assignments.csv", "split_summary.csv", "leakage_report.csv", "split_metadata.json"],
        "candidates": ["draft_candidate_pool.csv", "candidate_context_statistics.csv", "candidate_leakage_report.csv", "candidate_generation_summary.json", "draft_candidate_label_audit.csv", "candidate_reference_coverage.csv", "candidate_coverage_summary.json"],
        "review_preparation": ["train_review_queue.csv", "train_selection_key.csv", "review_preparation_summary.json"],
        "extended_leakage_audit": ["entity_alias_review.csv", "transaction_duplicate_review.csv", "extended_leakage_summary.json"]
    }
    for folder, names in groups.items():
        for name in names:
            path = base / folder / name
            if path.as_posix() in known:
                raise ValueError(f"Duplicate inventory path: {path}")
            mote["files"].append(describe_file(data_root, path, "g1_readiness_evidence"))
            known.add(path.as_posix())
    for name in ["g1_dataset_requirement_matrix.csv", "g1_dataset_requirement_summary.json"]:
        path = Path("assessment_reports") / name
        if path.as_posix() in known:
            raise ValueError(f"Duplicate inventory path: {path}")
        manifest["assessment_files"].append(describe_file(data_root, path, "g1_readiness_evidence"))
        known.add(path.as_posix())
    audit = read_json(data_root / "assessment_reports/g1_dataset_requirement_summary.json")
    if audit["scope"] != "WEEK_2_G1_READINESS" or audit["requirements_satisfied"] or audit["official_training_split"] or audit["official_test_contexts"] or audit["verified_labels"]["total"]:
        raise ValueError("Unexpected G1 audit state; review approval evidence first.")
    entries = [e for source in manifest["sources"] for e in source["files"]] + manifest["assessment_files"]
    hashes = {e["path"]: e["sha256"] for e in entries}
    if len(entries) != 119 or len(hashes) != 119:
        raise ValueError("Expected 119 unique evidence files.")
    checked = audit["checked_sha256"]
    if len(checked) != 19 or any(hashes.get(path) != digest for path, digest in checked.items()):
        raise ValueError("G1 audit checksum mismatch.")
    evidence = audit["moteml"]
    split = read_json(data_root / base / "split_metadata.json")
    coverage = read_json(data_root / base / "candidates/candidate_coverage_summary.json")
    review = read_json(data_root / base / "review_preparation/review_preparation_summary.json")
    screening = read_json(data_root / base / "extended_leakage_audit/extended_leakage_summary.json")
    for key, value in [("source_partition", split), ("coverage", coverage), ("review_preparation", review), ("extended_leakage", screening)]:
        if evidence[key] != value:
            raise ValueError(f"G1 audit summary mismatch: {key}")
    manifest.update({"manifest_version": "0.4", "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                     "g1_dataset_requirement_audit": audit, "previous_inventory_verification": verification})
    mote.update({"draft_split_status": "SOURCE_FIRST_DRAFT_FEASIBLE", "exploratory_contexts": evidence["exploratory_contexts"], "exploratory_candidate_objects": evidence["candidate_objects"]})
    manifest["dataset_requirements"].update({"moteml_exploratory_contexts": evidence["exploratory_contexts"], "moteml_exploratory_candidate_objects": evidence["candidate_objects"], "moteml_draft_test_contexts": evidence["draft_test_contexts"], "review_pairs_prepared": review["selected_pairs"]})
    manifest["week2_scope"].update({"source_first_split_feasible": split["source_partition_feasible"], "current_moteml_split": "week2_source_partition", "strict_split_is_historical": True})
    manifest["remaining_issues"] = [x for x in manifest["remaining_issues"] if x != "MoteML strict candidate-ledger grouping prevents a usable independent split in the current pool."]
    manifest["remaining_issues"].extend(["Source-first partition is exploratory, not an official independent test.", f"Unresolved entity alias flags: {screening['entity_alias_flags']}; semantic paraphrase audit incomplete.", "Review queue is unverified; independent labeling and adjudication pending."])
    manifest["inventory_summary"].update({"g1_additional_files": 20, "total_files": len(entries), "by_source": {source["name"]: len(source["files"]) for source in manifest["sources"]}, "assessment_files": len(manifest["assessment_files"])})
    manifest["storage_policy"]["partition_backup_note"] = "Historical before-alias backup is retained locally outside the active inventory."
    manifest["approval"].update({"G0": "PENDING", "G1": "NOT_COMPLETED", "approved_at": None})
    return manifest


# Extend v0.4 without rewriting any previously hashed evidence.
def build_final_review_manifest(data_root, manifest):
    if manifest.get("manifest_version") != "0.4":
        raise ValueError("Use the existing v0.4 manifest.")
    old = [e for source in manifest["sources"] for e in source["files"]] + manifest["assessment_files"]
    known = {e["path"] for e in old}
    verification = verify_manifest_files(manifest, data_root)
    if len(old) != 119 or len(known) != 119 or not verification["passed"]:
        raise ValueError("v0.4 inventory verification failed")
    mote = next(source for source in manifest["sources"] if source["name"] == "MoteML")
    base = Path("MoteML/splits/week2_source_partition")
    groups = {
        "review_evidence": ["source_evidence_summary.json", "train_source_evidence.csv"],
        "ambiguity_review": ["ambiguity_review_summary.json", "held_ambiguity_queue.csv", "train_review_queue.csv", "train_selection_key.csv", "train_source_evidence.csv"],
        "independent_review": ["adjudication_template.csv", "double_review_ids.csv", "pending_review_audit.json", "reviewer1_template.csv", "reviewer2_template.csv", "review_plan.json"]
    }
    for folder, names in groups.items():
        for name in names:
            path = base / folder / name
            if path.as_posix() in known:
                raise ValueError(f"Duplicate inventory path: {path}")
            mote["files"].append(describe_file(data_root, path, "final_review_evidence"))
            known.add(path.as_posix())
    for name in ("g1_final_requirement_matrix.csv", "g1_final_requirement_summary.json"):
        path = Path("assessment_reports") / name
        if path.as_posix() in known:
            raise ValueError(f"Duplicate inventory path: {path}")
        manifest["assessment_files"].append(describe_file(data_root, path, "final_review_audit"))
        known.add(path.as_posix())
    audit = read_json(data_root / "assessment_reports/g1_final_requirement_summary.json")
    if audit["scope"] != "WEEK_2_FINAL_REVIEW_READINESS" or audit["requirements_satisfied"] or audit["verified_labels"]["total"] or audit["official_test_contexts"]:
        raise ValueError("Unexpected final review audit state")
    entries = [e for source in manifest["sources"] for e in source["files"]] + manifest["assessment_files"]
    hashes = {e["path"]: e["sha256"] for e in entries}
    if len(entries) != 134 or len(hashes) != 134 or any(hashes.get(path) != value for path, value in audit["checked_sha256"].items()):
        raise ValueError("Final inventory or audit checksum mismatch")
    review = audit["final_review"]
    for key, path in (("source_evidence", "review_evidence/source_evidence_summary.json"), ("ambiguity", "ambiguity_review/ambiguity_review_summary.json"), ("review_plan", "independent_review/review_plan.json"), ("pending_review_audit", "independent_review/pending_review_audit.json")):
        if review[key] != read_json(data_root / base / path):
            raise ValueError(f"Final audit summary mismatch: {key}")
    manifest.update({"manifest_version": "0.5", "updated_at_utc": datetime.now(timezone.utc).isoformat(), "g1_final_review_audit": audit, "previous_inventory_verification": verification})
    manifest["dataset_requirements"].update({"review_pairs_prepared": review["ambiguity"]["revised_review_pairs"], "held_ambiguity_pairs": review["ambiguity"]["held_unknown_pairs"], "proposed_hard_negative_percent": review["ambiguity"]["proposed_hard_negative_percent"], "double_review_pairs_prepared": review["review_plan"]["double_review_pairs"], "actual_double_review_pairs": review["pending_review_audit"]["paired_completed"]})
    manifest["inventory_summary"].update({"final_review_additional_files": 15, "total_files": len(entries), "by_source": {source["name"]: len(source["files"]) for source in manifest["sources"]}, "assessment_files": len(manifest["assessment_files"])})
    manifest["remaining_issues"].append("Review templates prepared; actual independent review and official labels remain absent.")
    manifest["approval"].update({"G0": "PENDING", "G1": "NOT_COMPLETED", "approved_at": None})
    return manifest


def build_supplemental_manifest(data_root, manifest):
    if manifest.get('manifest_version') != '0.5':
        raise ValueError('Use the existing v0.5 manifest.')
    old = [e for s in manifest['sources'] for e in s['files']] + manifest['assessment_files']
    known = {e['path'] for e in old}
    verification = verify_manifest_files(manifest, data_root)
    if len(old) != 134 or len(known) != 134 or not verification['passed']:
        raise ValueError('v0.5 inventory verification failed')
    def append(target, folder, names, stage):
        for name in names:
            path = Path(folder) / name
            if path.as_posix() in known:
                raise ValueError(f'Duplicate inventory path: {path}')
            target.append(describe_file(data_root,path,stage))
            known.add(path.as_posix())
    mote = next(s for s in manifest['sources'] if s['name']=='MoteML')
    append(mote['files'],'MoteML/splits/week2_source_partition/review_evidence', ['G1_benchmark_evidence_review.csv','G1_benchmark_labels_provisional.csv','G1_benchmark_labels_audit.json'],'benchmark_evidence')
    balt = {'name':'Baltimore','role':'external_development_evidence_only','version':'sample pinned by SHA256','url':'https://services1.arcgis.com/UWYHeuuJISiGmgXx/arcgis/rest/services/OpenCheckbookFY2022_Through_Present/FeatureServer/0/query','license_verified':False,'source_rights':'PENDING_VERIFICATION','official_split_status':'NOT_CREATED','bank_data_origin':'PAYMENT_REGISTER_PROXY','files':[]}
    for folder,names in {
        'raw':['payment_sample.json','group_completeness.csv','group_balance_audit.csv','eligible_payment_groups.csv'],
        'evidence':['group_screening.csv','payment_contexts.csv','allocation_records.csv','historical_allocation_references.csv','baltimore_evidence_summary.json'],
        'candidate_preparation':['draft_candidate_pool.csv','candidate_context_statistics.csv','candidate_generation_summary.json','draft_candidate_label_audit.csv','candidate_reference_coverage.csv','candidate_coverage_summary.json']
    }.items():
        append(balt['files'],'Baltimore/'+folder,names,'external_development_evidence')
    manifest['sources'].append(balt)
    append(manifest['assessment_files'],'assessment_reports/cross_source_leakage',['cross_source_comparisons.csv','cross_source_transaction_review.csv','cross_source_leakage_summary.json'],'cross_source_screening')
    append(manifest['assessment_files'],'assessment_reports',['g1_supplemental_requirement_matrix.csv','g1_supplemental_requirement_summary.json'],'supplemental_audit')
    audit = read_json(data_root/'assessment_reports/g1_supplemental_requirement_summary.json')
    entries = [e for s in manifest['sources'] for e in s['files']] + manifest['assessment_files']
    hashes = {e['path']:e['sha256'] for e in entries}
    if len(entries)!=157 or len(hashes)!=157 or any(hashes.get(path)!=value for path,value in audit['checked_sha256'].items()):
        raise ValueError('Supplemental inventory or audit checksum mismatch')
    if audit['scope']!='WEEK_2_SUPPLEMENTAL_G1_READINESS' or audit['requirements_satisfied'] or audit['verified_labels']['total'] or audit['official_test_contexts']:
        raise ValueError('Unexpected supplemental audit state')
    ev = audit['supplemental_evidence']
    balt.update({'exploratory_contexts':ev['baltimore_evidence']['screened_contexts'],'exploratory_candidate_objects':ev['baltimore_generation']['candidate_objects'],'amount_basis':'RECORDED_PAYMENT_ALLOCATION_NOT_OPEN_BALANCE'})
    manifest.update({'manifest_version':'0.6','updated_at_utc':datetime.now(timezone.utc).isoformat(),'g1_supplemental_audit':audit,'previous_inventory_verification':verification})
    manifest['dataset_requirements'].update({'moteml_benchmark_pairs':ev['moteml_benchmark']['pairs'],'baltimore_exploratory_contexts':balt['exploratory_contexts'],'baltimore_exploratory_candidate_objects':balt['exploratory_candidate_objects'],'verified_labeled_pairs':0,'verified_test_contexts':0,'requirements_satisfied':False})
    manifest['inventory_summary'].update({'supplemental_additional_files':23,'total_files':len(entries),'dataset_sources':3,'by_source':{s['name']:len(s['files']) for s in manifest['sources']},'assessment_files':len(manifest['assessment_files'])})
    manifest['remaining_issues'].extend(['Baltimore uses payment allocations rather than open invoices; one-to-many coverage is limited.','Cross-source screening does not certify entity, invoice or semantic independence.','Benchmark exact-group labels are not official business labels.','Baltimore dataset-specific rights remain pending.'])
    manifest['approval'].update({'G0':'PENDING','G1':'NOT_COMPLETED','approved_at':None})
    return manifest


def build_benchmark_final_manifest(data_root, manifest):
    if manifest.get('manifest_version') != '0.6':
        raise ValueError('Use verified v0.6 manifest.')
    old = [e for source in manifest['sources'] for e in source['files']] + manifest['assessment_files']
    hashes = {e['path']: e['sha256'] for e in old}
    verification = verify_manifest_files(manifest, data_root)
    if len(old) != 157 or len(hashes) != 157 or not verification['passed']:
        raise ValueError('v0.6 inventory verification failed')
    path = Path('assessment_reports/G1_full_benchmark_recomputation.json')
    report = read_json(data_root / path)
    if report['scope'] != 'PUBLISHED_EXACT_GROUP_RECOMPUTATION_NOT_OFFICIAL' or any(report[k] for k in ('primary_completed','secondary_completed','official_labels','official_test_contexts','no_match_verified')) or report['g0'] != 'PENDING' or report['g1'] != 'NOT_COMPLETED':
        raise ValueError('Unexpected benchmark review state')
    if (report['candidate_pairs_recomputed'], report['selected_pairs_recomputed'], report['reference_amounts_recomputed']) != (73515, 5000, 2486):
        raise ValueError('Unexpected benchmark counts')
    aliases = {'pool':'splits/week2_source_partition/candidates/draft_candidate_pool.csv','provisional':'splits/week2_source_partition/review_evidence/G1_benchmark_labels_provisional.csv'}
    for key, value in report['input_sha256'].items():
        name = 'MoteML/' + aliases.get(key,key)
        if hashes.get(name) != value:
            raise ValueError(f'Benchmark input checksum mismatch: {name}')
    if sum(x['contexts'] for x in report['splits'].values()) != 2486 or sum(x['exact_group_pairs'] + x['disjoint_group_pairs'] + x['partial_overlap_unknown_pairs'] for x in report['splits'].values()) != 73515:
        raise ValueError('Benchmark split totals mismatch')
    if path.as_posix() in hashes:
        raise ValueError('Duplicate evidence path')
    manifest['assessment_files'].append(describe_file(data_root,path,'benchmark_recomputation'))
    manifest.update({'manifest_version':'0.7','updated_at_utc':datetime.now(timezone.utc).isoformat(),'benchmark_recomputation':report,'previous_inventory_verification':verification})
    manifest['inventory_summary'].update({'benchmark_final_additional_files':1,'total_files':158,'assessment_files':len(manifest['assessment_files'])})
    return manifest


def build_scope_manifest(data_root, manifest):
    if manifest.get('manifest_version') != '0.7':
        raise ValueError('Use verified v0.7 manifest.')
    verification = verify_manifest_files(manifest, data_root)
    if not verification['passed'] or verification['checked_files'] != 158:
        raise ValueError('v0.7 checksum verification failed')
    path = Path('assessment_reports/G1_benchmark_scope_audit.json')
    report = read_json(data_root / path)
    from audit_dataset_requirements import audit_benchmark_scope
    if report != audit_benchmark_scope(data_root):
        raise ValueError('Scope audit differs from recomputation')
    manifest['assessment_files'].append(describe_file(data_root,path,'benchmark_scope_audit'))
    manifest.update({'manifest_version':'0.8','updated_at_utc':datetime.now(timezone.utc).isoformat(),'benchmark_scope_audit':report,'previous_inventory_verification':verification})
    manifest['inventory_summary'].update({'total_files':159,'assessment_files':len(manifest['assessment_files'])})
    return manifest


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data-root",
        type=Path,
        required=True
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_MANIFEST
    )

    parser.add_argument(
        "--verify-only",
        action="store_true"
    )

    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--week2", action="store_true")
    modes.add_argument("--g1", action="store_true")
    modes.add_argument("--final-review", action="store_true")
    modes.add_argument("--supplemental", action="store_true")
    modes.add_argument("--benchmark-final", action="store_true")
    modes.add_argument("--benchmark-scope", action="store_true")
    args = parser.parse_args()

    if args.verify_only:

        manifest = read_json(args.output)

        verification = verify_manifest_files(
            manifest,
            args.data_root
        )

        print("\nCHECKSUM VERIFICATION")

        print(json.dumps(
            verification,
            indent=4
        ))

        if not verification["passed"]:
            raise RuntimeError(
                "Checksum verification failed."
            )

        return

    if args.benchmark_scope:
        manifest = build_scope_manifest(args.data_root, read_json(args.output))
    elif args.benchmark_final:
        manifest = build_benchmark_final_manifest(args.data_root, read_json(args.output))
    elif args.supplemental:
        manifest = build_supplemental_manifest(args.data_root, read_json(args.output))
    elif args.final_review:
        manifest = build_final_review_manifest(args.data_root, read_json(args.output))
    elif args.g1:
        manifest = build_g1_manifest(args.data_root, read_json(args.output))
    else:
        builder = build_week2_manifest if args.week2 else build_manifest
        manifest = builder(args.data_root)

    verification = verify_manifest_files(
        manifest,
        args.data_root
    )

    manifest["checksum_verification"] = (
        verification
    )

    if not verification["passed"]:
        raise RuntimeError(
            "Checksum verification failed."
        )

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = args.output.with_name(args.output.name + ".tmp")
    with temporary.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            ensure_ascii=False,
            indent=4,
            allow_nan=False
        )

    temporary.replace(args.output)

    print("\n" + "=" * 65)
    print("MANIFEST SUMMARY")
    print("=" * 65)

    for source in manifest["sources"]:

        print(
            source["name"],
            "files:",
            len(source["files"])
        )

    print(
        "Assessment files:",
        len(manifest["assessment_files"])
    )

    print(
        "Total verified files:",
        verification["checked_files"]
    )

    print(
        "Checksum verification:",
        verification["passed"]
    )

    print(
        "Manifest:",
        args.output
    )

    print("Status: DRAFT_PENDING_G0")
    print("G1: NOT_COMPLETED")
    print("No raw data modified.")
    print("No training performed.")


if __name__ == "__main__":
    main()
