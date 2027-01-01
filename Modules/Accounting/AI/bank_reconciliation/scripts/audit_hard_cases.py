
import argparse
import json
from decimal import Decimal
from pathlib import Path

import pandas as pd


def read_csv(path):
    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        low_memory=False
    )


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def audit_week2(mote, reports):
    """Summarize draft review candidates and separate business fixtures."""
    prepared = mote / "candidate_preparation"
    pool = read_csv(prepared / "draft_candidate_pool.csv")
    labels = read_csv(prepared / "draft_candidate_label_audit.csv")
    coverage = read_csv(prepared / "candidate_reference_coverage.csv")
    if pool["candidate_id"].duplicated().any() or labels["candidate_id"].duplicated().any():
        raise ValueError("Duplicate candidate or label IDs.")
    if set(pool["candidate_id"]) != set(labels["candidate_id"]):
        raise ValueError("Candidate/label mismatch.")
    if coverage["context_id"].duplicated().any():
        raise ValueError("Duplicate coverage contexts.")
    if labels["relevance_label"].ne("").any():
        raise ValueError("Expected draft labels only.")
    joined = pool.merge(labels[["candidate_id", "context_id", "draft_label_status"]],
                        on=["candidate_id", "context_id"], validate="one_to_one")
    if len(joined) != len(pool):
        raise ValueError("Candidate context mismatch.")
    hard = joined[joined["draft_label_status"].eq("HARD_NEGATIVE_REVIEW_CANDIDATE")]
    ordinary = joined[joined["draft_label_status"].eq("NEGATIVE_REVIEW_CANDIDATE")]
    exact = hard[hard["amount_difference"].map(lambda x: Decimal(x) == 0)]
    total = len(hard) + len(ordinary)
    # Keep all review candidates; do not resample before the group split.
    summary = {
        "status": "DRAFT_PENDING_G0",
        "total_candidates": len(pool),
        "negative_review_candidates": len(ordinary),
        "hard_negative_review_candidates": len(hard),
        "hard_negative_review_percent": round(100 * len(hard) / total, 4) if total else None,
        "hard_negative_contexts": int(hard["context_id"].nunique()),
        "exact_amount_hard_negative_candidates": len(exact),
        "near_amount_hard_negative_candidates": len(hard) - len(exact),
        "negative_reference_contexts": int(coverage["reference_contains_negative_amount"].str.lower().eq("true").sum()),
        "verified_hard_negatives": 0,
        "official_hard_negative_percent": None,
        "official_floor_verified": False,
        "resampling_performed": False,
    }
    # Illustrative VND fixtures only. Expected behavior is a draft contract,
    # not an observed model result or independently verified ground truth.
    fixtures = [
        ("F01", "PARTIAL_PAYMENT", "4000000", "A: original 10000000; paid 6000000 before cutoff", "A", "Use remaining 4000000, not original amount"),
        ("F02", "GROUPED_INVOICES", "5000000", "A: 2000000; B: 3000000", "A+B", "Propose group; human validates allocations"),
        ("F03", "BANK_FEE", "5011000", "A: 5000000; possible fee 11000", "A (review)", "Flag possible fee; policy pending G0"),
        ("F04", "CUTOFF", "4000000", "A: available 2026-12-20; B: available 2026-12-28; cutoff 2026-12-25", "A", "Exclude B even if amount matches"),
        ("F05", "SAME_AMOUNT_DIFFERENT_ENTITY", "4000000", "A: vendor X; B: vendor Y; both 4000000; bank vendor X", "A (review)", "Do not decide by amount alone"),
        ("F06", "WRONG_CURRENCY", "4000000", "Bank VND; A: 4000000 USD", "ABSTAIN", "Do not match incompatible currency"),
        ("F07", "MISSING_LEDGER", "4000000", "No eligible ledger", "ABSTAIN", "Manual review; no automatic posting"),
        ("F08", "GROUP_AND_FEE_AND_CUTOFF", "5011000", "A: 2000000; B: 3000000; possible fee 11000; C: 5000000 available after cutoff", "A+B (review)", "Exclude C; flag fee; human validates group"),
    ]
    frame = pd.DataFrame(fixtures, columns=["fixture_id", "hard_case", "bank_amount", "scenario", "expected_proposal", "expected_behavior"])
    frame["currency"] = "VND"
    frame["data_origin"] = "SYNTHETIC_FIXTURE"
    frame["status"] = "DRAFT_PENDING_G0"
    frame["official_dataset_eligible"] = False
    frame["executed"] = False
    frame.to_csv(reports / "week2_business_fixtures.csv", index=False, encoding="utf-8-sig")
    summary["synthetic_fixtures_generated"] = len(frame)
    summary["synthetic_fixtures_executed"] = 0
    (reports / "week2_hard_case_summary.json").write_text(json.dumps(summary, indent=4, allow_nan=False), encoding="utf-8")
    print("\nWEEK 2 HARD CASE REVIEW")
    print(json.dumps(summary, indent=4))


def prepare_partitioned_review(root, seed):
    """Prepare a train-only review queue, not a verified training dataset."""
    import hashlib

    folder = root / "MoteML" / "splits" / "week2_source_partition"
    prepared = folder / "candidates"
    audit = read_json(prepared / "candidate_coverage_summary.json")
    generation = read_json(prepared / "candidate_generation_summary.json")
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    paths = {name: prepared / name for name in (
        "draft_candidate_pool.csv", "draft_candidate_label_audit.csv",
        "candidate_reference_coverage.csv")}
    for name, path in paths.items():
        expected = (generation if name == "draft_candidate_pool.csv" else audit)["output_sha256"][name]
        if digest(path) != expected:
            raise ValueError(f"Checksum mismatch: {name}")
    pool, labels, coverage = (read_csv(path) for path in paths.values())
    assignments_path = folder / "context_assignments.csv"
    if digest(assignments_path) != audit["input_sha256"]["context_assignments"]:
        raise ValueError("Context assignment checksum mismatch")
    assignments = read_csv(assignments_path)
    for frame, key in ((pool, "candidate_id"), (labels, "candidate_id"),
                       (coverage, "context_id"), (assignments, "context_id")):
        if frame[key].eq("").any() or frame[key].duplicated().any():
            raise ValueError(f"Invalid or duplicate {key}")
    if set(pool.candidate_id) != set(labels.candidate_id):
        raise ValueError("Candidate/label mismatch")
    mapping = assignments.set_index("context_id")["split"]
    for frame in (pool, labels, coverage):
        if not frame.split.eq(frame.context_id.map(mapping)).all():
            raise ValueError("Split mismatch")
    if set(coverage.context_id) != set(assignments.context_id):
        raise ValueError("Coverage context mismatch")
    if labels.relevance_label.ne("").any() or labels.is_hard_negative.ne("").any():
        raise ValueError("Expected unverified draft labels")
    joined = pool.merge(labels[["candidate_id", "context_id", "split", "draft_label_status"]],
                        on=["candidate_id", "context_id", "split"], validate="one_to_one")
    if len(joined) != len(pool) or len(pool) != audit["total_candidates"]:
        raise ValueError("Candidate count mismatch")
    if audit["cross_split_candidate_ledger_violations"] != 0 or any(
            x["overlap_count"] for x in audit["candidate_ledger_overlap_checks"]):
        raise ValueError("Candidate leakage detected")
    train = joined[joined.split.eq("draft_train")]
    targets = {"HISTORICAL_POSITIVE_CANDIDATE": 1462,
               "HARD_NEGATIVE_REVIEW_CANDIDATE": 1500,
               "NEGATIVE_REVIEW_CANDIDATE": 2038}
    selected = []
    for status, count in targets.items():
        available = train[train.draft_label_status.eq(status)].sort_values("candidate_id")
        if len(available) < count:
            raise ValueError(f"Insufficient review candidates: {status}")
        selected.append(available.sample(n=count, random_state=seed))
    queue = pd.concat(selected, ignore_index=True).sort_values(["context_id", "candidate_id"])
    queue["review_status"] = "PENDING"
    for column in ("relevance_label", "is_hard_negative", "reviewer_id", "review_note",
                   "second_reviewer_id", "second_relevance_label", "second_is_hard_negative",
                   "adjudication_note"):
        queue[column] = ""
    # Hide proposed labels from the reviewer-facing queue; retain a separate selection key.
    key = queue[["candidate_id", "context_id", "draft_label_status"]].copy()
    queue = queue.drop(columns=["draft_label_status"])
    output = folder / "review_preparation"
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise FileExistsError("Review directory is not empty; preserve existing review work")
    queue.to_csv(output / "train_review_queue.csv", index=False, encoding="utf-8-sig")
    key.to_csv(output / "train_selection_key.csv", index=False, encoding="utf-8-sig")
    summary = {
        "status": "REVIEW_PENDING_NOT_OFFICIAL", "seed": seed,
        "selected_pairs": len(queue), "selected_contexts": int(queue.context_id.nunique()),
        "selection_distribution": targets,
        "proposed_hard_negative_percent": round(100 * 1500 / (1500 + 2038), 4),
        "full_pool_hard_negative_review_percent": audit["hard_negative_review_percent"],
        "validation_test_resampled": False, "verified_labels_generated": 0,
        "official_hard_negative_percent": None, "official_test_contexts": 0,
        "official_floor_verified": False,
        "input_sha256": {name: digest(path) for name, path in paths.items()},
        "output_sha256": {name: digest(output / name) for name in
                          ("train_review_queue.csv", "train_selection_key.csv")},
    }
    (output / "review_preparation_summary.json").write_text(
        json.dumps(summary, indent=4, allow_nan=False), encoding="utf-8")
    print(json.dumps(summary, indent=4))
    print(f"Output: {output}")


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", required=True)
    parser.add_argument("--prepare-review", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    root = Path(args.data_root)
    if args.prepare_review:
        prepare_partitioned_review(root, args.seed)
        return

    bench = root / "BenchRec"
    mote = root / "MoteML"

    reports = root / "assessment_reports"
    reports.mkdir(parents=True, exist_ok=True)

    # BENCHREC

    decoded = read_csv(
        bench / "transformed"
        / "decoded_allocation_references.csv"
    )

    business = read_csv(
        bench / "transformed"
        / "business_rule_audit_v2.csv"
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

    coverage = read_csv(
        bench / "candidate_preparation"
        / "candidate_reference_coverage_v2.csv"
    )

    ledger = read_csv(
        bench / "transformed"
        / "benchrec_train_side_a.csv"
    )

    if candidates["candidate_id"].duplicated().any():
        raise ValueError("Duplicate candidate IDs.")

    if labels["candidate_id"].duplicated().any():
        raise ValueError("Duplicate label IDs.")

    if set(candidates["candidate_id"]) != set(
        labels["candidate_id"]
    ):
        raise ValueError("Candidate/label mismatch.")

    # Unknown targets are not confirmed no-match.

    unknown_targets = int(
        decoded["target_type"]
        .eq("UNKNOWN_TARGET")
        .sum()
    )

    group_targets = int(
        decoded["target_type"]
        .eq("GROUP_TARGET")
        .sum()
    )

    missing_allocation_members = int(
        pd.to_numeric(
            decoded["missing_members"],
            errors="raise"
        ).gt(0).sum()
    )

    ambiguous_references = int(
        decoded["reference_status"]
        .eq("AMBIGUOUS_ALLOCATION")
        .sum()
    )

    passed = business[
        business["preliminary_status"]
        == "PRELIMINARY_CHECKS_PASSED"
    ]

    passed_groups = int(
        passed["candidate_type"]
        .eq("ONE_TO_MANY")
        .sum()
    )

    joined = candidates.merge(
        labels[
            [
                "candidate_id",
                "draft_label_status",
                "historical_reference_overlap"
            ]
        ],
        on="candidate_id",
        how="inner",
        validate="one_to_one"
    )

    exact_amount = joined[
        joined["amount_difference"].map(
            lambda value: Decimal(value) == 0
        )
    ].copy()

    # Same-amount alternatives require review.
    # They are not automatically different customers.

    exact_alternatives = exact_amount[
        exact_amount["draft_label_status"]
        == "HARD_NEGATIVE_REVIEW_CANDIDATE"
    ]

    exact_alternative_contexts = int(
        exact_alternatives["context_id"].nunique()
    )

    currencies = sorted(
        set(ledger["currency"]) - {""}
    )

    missing_group_references = int(
        (
            coverage["reference_type"]
            .eq("ONE_TO_MANY")
            & coverage["reference_found"]
            .str.lower().eq("false")
        ).sum()
    )

    # Multiple simultaneous audit conditions.

    combined = business.copy()

    combined["review_condition_count"] = (
        combined["review_reasons"].map(
            lambda value: len({
                item for item in value.split("|")
                if item
            })
        )
    )

    combined_review_contexts = int(
        combined["review_condition_count"]
        .ge(2).sum()
    )

    # These are audit conditions, not confirmed
    # combined business hard cases.

    # MOTEML

    mote_bank = read_csv(
        mote / "transformed"
        / "bank_transactions.csv"
    )

    mote_ledger = read_csv(
        mote / "transformed"
        / "ledger_invoices.csv"
    )

    mote_refs = read_csv(
        mote / "transformed"
        / "matching_references.csv"
    )

    if mote_refs["context_id"].duplicated().any():
        raise ValueError(
            "Duplicate MoteML context references."
        )

    if set(mote_bank["context_id"]) != set(
        mote_refs["context_id"]
    ):
        raise ValueError(
            "MoteML context/reference mismatch."
        )

    mote_refs["reference_group_size"] = (
        mote_refs["reference_ledger_ids"].map(
            lambda value: len(json.loads(value))
        )
    )

    complete = mote_refs[
        mote_refs["reference_status"]
        == "REFERENCES_PRESENT"
    ]

    incomplete = mote_refs[
        mote_refs["reference_status"]
        == "INCOMPLETE_GROUND_TRUTH"
    ]

    mote_multi = int(
        complete["reference_group_size"]
        .gt(1).sum()
    )

    mote_large_groups = int(
        complete["reference_group_size"]
        .gt(3).sum()
    )

    # Find equal recorded invoice amounts
    # belonging to different vendors.

    invoices = mote_ledger.copy()

    invoices["amount_key"] = invoices[
        "recorded_amount"
    ].map(
        lambda value: str(
            Decimal(value).normalize()
        )
    )

    amount_groups = (
        invoices.groupby(
            ["region", "amount_key"]
        )["vendor"]
        .nunique()
        .reset_index(name="vendor_count")
    )

    repeated_amount_groups = amount_groups[
        amount_groups["vendor_count"] > 1
    ]

    # Evidence matrix.

    evidence = [
        {
            "case_id": "HC01",
            "hard_case": "BANK_FEE",
            "source": "BenchRec / MoteML",
            "observed_count": None,
            "evidence_status": "NOT_VERIFIED",
            "note": (
                "Amount differences alone do not "
                "prove the existence of bank fees."
            )
        },
        {
            "case_id": "HC02",
            "hard_case": "SAME_AMOUNT_DIFFERENT_ENTITY",
            "source": "BenchRec",
            "observed_count": len(exact_alternatives),
            "evidence_status": "REVIEW_REQUIRED",
            "note": (
                "Exact-amount alternatives; "
                "entity identity not verified."
            )
        },
        {
            "case_id": "HC02",
            "hard_case": "SAME_AMOUNT_DIFFERENT_ENTITY",
            "source": "MoteML",
            "observed_count": len(
                repeated_amount_groups
            ),
            "evidence_status": "STRUCTURAL_EVIDENCE",
            "note": (
                "Region/amount groups containing "
                "multiple distinct vendor names; "
                "not verified negative candidates."
            )
        },
        {
            "case_id": "HC03",
            "hard_case": "GROUPED_INVOICES",
            "source": "BenchRec",
            "observed_count": passed_groups,
            "evidence_status": "PRELIMINARY_REFERENCE",
            "note": (
                "Multi-ledger references passing "
                "preliminary business checks."
            )
        },
        {
            "case_id": "HC03",
            "hard_case": "GROUPED_INVOICES",
            "source": "MoteML",
            "observed_count": mote_multi,
            "evidence_status": "REFERENCE_PRESENT",
            "note": (
                "Complete multi-invoice references; "
                "open balances not verified."
            )
        },
        {
            "case_id": "HC04",
            "hard_case": "WRONG_CURRENCY",
            "source": "BenchRec / MoteML",
            "observed_count": None,
            "evidence_status": "NOT_VERIFIED",
            "note": (
                "BenchRec observed currencies: "
                + ", ".join(currencies)
                + ". MoteML currency unverified."
            )
        },
        {
            "case_id": "HC05",
            "hard_case": "MISSING_LEDGER",
            "source": "MoteML",
            "observed_count": len(incomplete),
            "evidence_status": "INCOMPLETE_REFERENCE",
            "note": (
                "Incomplete reference does not "
                "prove a genuine missing-ledger case."
            )
        },
        {
            "case_id": "HC06",
            "hard_case": "NO_MATCH",
            "source": "BenchRec",
            "observed_count": unknown_targets,
            "evidence_status": "UNKNOWN_TARGET",
            "note": (
                "Missing target is not confirmed "
                "no-match ground truth."
            )
        },
        {
            "case_id": "HC07",
            "hard_case": "COMBINED_HARD_CASES",
            "source": "BenchRec",
            "observed_count": combined_review_contexts,
            "evidence_status": "REVIEW_REQUIRED",
            "note": (
                "Multiple audit conditions; "
                "business hard cases not verified."
            )
        }
    ]

    evidence_frame = pd.DataFrame(evidence)

    summary = {
        "status": "DRAFT_PENDING_G0",
        "benchrec": {
            "unknown_targets": unknown_targets,
            "group_targets": group_targets,
            "ambiguous_references": ambiguous_references,
            "missing_allocation_member_contexts": (
                missing_allocation_members
            ),
            "preliminary_passed_group_contexts": (
                passed_groups
            ),
            "exact_amount_alternative_candidates": (
                len(exact_alternatives)
            ),
            "exact_amount_alternative_contexts": (
                exact_alternative_contexts
            ),
            "observed_currencies": currencies,
            "group_references_missing_from_pool": (
                missing_group_references
            ),
            "multiple_audit_condition_contexts": (
                combined_review_contexts
            )
        },
        "moteml": {
            "total_contexts": len(mote_bank),
            "ledger_rows": len(mote_ledger),
            "complete_references": len(complete),
            "incomplete_references": len(incomplete),
            "complete_multi_invoice_references": (
                mote_multi
            ),
            "complete_groups_larger_than_three": (
                mote_large_groups
            ),
            "same_amount_multiple_vendor_groups": (
                len(repeated_amount_groups)
            )
        },
        "verified_no_match_contexts": 0,
        "verified_hard_negative_labels": 0,
        "verified_bank_fee_cases": 0,
        "verified_wrong_currency_cases": 0,
        "verified_combined_hard_cases": 0,
        "all_required_hard_cases_verified": False,
        "synthetic_cases_generated": 0,
        "verified_labels_generated": 0
    }

    evidence_path = (
        reports / "hard_case_evidence_matrix.csv"
    )

    summary_path = (
        reports / "hard_case_audit_summary.json"
    )

    evidence_frame.to_csv(
        evidence_path,
        index=False,
        encoding="utf-8-sig"
    )

    summary_path.write_text(
        json.dumps(
            summary,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("=" * 65)
    print("HARD CASE AND NO-MATCH AUDIT")
    print("=" * 65)

    print("\n1. BENCHREC EVIDENCE")

    for key, value in summary["benchrec"].items():
        print(f"{key}: {value}")

    print("\n2. MOTEML EVIDENCE")

    for key, value in summary["moteml"].items():
        print(f"{key}: {value}")

    print("\n3. HARD CASE EVIDENCE MATRIX")

    for item in evidence:

        print(
            f"{item['case_id']} | "
            f"{item['source']} | "
            f"{item['observed_count']} | "
            f"{item['evidence_status']}"
        )

    print("\n4. VERIFIED RESULTS")
    print("Verified no-match contexts: 0")
    print("Verified hard negatives: 0")
    print("All required hard cases verified: False")

    print("\n5. OUTPUT FILES")
    print(evidence_path)
    print(summary_path)

    print("\n" + "=" * 65)
    print("HARD CASE AUDIT COMPLETED")
    print("No synthetic cases generated by week-one audit.")
    print("No raw data modified.")
    print("No verified labels generated.")
    print("Status: DRAFT_PENDING_G0")
    print("=" * 65)

    audit_week2(mote, reports)


if __name__ == "__main__":
    main()
