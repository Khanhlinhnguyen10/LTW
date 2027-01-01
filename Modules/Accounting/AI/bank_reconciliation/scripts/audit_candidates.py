"""Grouped week-one workflows. Select a workflow before its original CLI options."""
import sys

def run_audit_candidate_coverage():
    import argparse
    import json
    from collections import Counter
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


    def parse_ids(value):

        ids = json.loads(value)

        if not isinstance(ids, list):
            raise ValueError("Invalid ledger ID list.")

        if not ids or len(ids) != len(set(ids)):
            raise ValueError("Empty or duplicate ledger IDs.")

        return frozenset(ids)


    def percentage(value, total):

        return round(
            value / total * 100, 4
        ) if total else 0.0


    def main():

        parser = argparse.ArgumentParser()

        parser.add_argument(
            "--data-root",
            required=True
        )

        parser.add_argument(
            "--hard-amount-ratio",
            default="0.01"
        )

        parser.add_argument(
            "--hard-date-days",
            type=float,
            default=3
        )

        args = parser.parse_args()

        hard_ratio = Decimal(
            args.hard_amount_ratio
        )

        if (
            not hard_ratio.is_finite()
            or hard_ratio < 0
            or args.hard_date_days < 0
        ):
            raise ValueError("Invalid hard-negative settings.")

        base = Path(args.data_root) / "BenchRec"

        prepared = base / "candidate_preparation"
        transformed = base / "transformed"
        reports = base / "reports"

        reports.mkdir(
            parents=True,
            exist_ok=True
        )

        contexts = read_csv(
            prepared / "draft_contexts.csv"
        )

        references = read_csv(
            prepared / "draft_context_references.csv"
        )

        candidates = read_csv(
            prepared / "draft_candidate_pool.csv"
        )

        ledger = read_csv(
            transformed / "benchrec_train_side_a.csv"
        )

        if contexts["context_id"].duplicated().any():
            raise ValueError("Duplicate contexts.")

        if references["context_id"].duplicated().any():
            raise ValueError("Duplicate reference contexts.")

        if candidates["candidate_id"].duplicated().any():
            raise ValueError("Duplicate candidate IDs.")

        if ledger["transaction_id"].duplicated().any():
            raise ValueError("Duplicate ledger IDs.")

        context_ids = set(contexts["context_id"])

        if context_ids != set(references["context_id"]):
            raise ValueError("Context/reference mismatch.")

        if not set(candidates["context_id"]).issubset(
            context_ids
        ):
            raise ValueError("Unknown candidate context.")

        candidates["heuristic_rank"] = pd.to_numeric(
            candidates["heuristic_rank"],
            errors="raise"
        )

        ledger["parsed_value_date"] = pd.to_datetime(
            ledger["value_date"],
            format="mixed",
            errors="coerce",
            utc=True
        )

        ledger["parsed_import_date"] = pd.to_datetime(
            ledger["import_date"],
            format="mixed",
            errors="coerce",
            utc=True
        )

        ledger_index = ledger.set_index(
            "transaction_id"
        ).to_dict("index")

        context_index = contexts.set_index(
            "context_id"
        ).to_dict("index")

        reference_index = references.set_index(
            "context_id"
        ).to_dict("index")

        candidate_groups = {
            context_id: group.sort_values(
                "heuristic_rank"
            )
            for context_id, group in
            candidates.groupby("context_id")
        }

        label_rows = []
        coverage_rows = []

        coverage_by_type = Counter()
        totals_by_type = Counter()
        label_counts = Counter()
        miss_counts = Counter()

        covered_contexts = 0
        top5_reference_hits = 0
        top3_reference_hits = 0
        reciprocal_rank_sum = 0.0

        print("=" * 65)
        print("BENCHREC CANDIDATE COVERAGE AUDIT")
        print("=" * 65)

        print("\n1. INPUT OVERVIEW")
        print("Contexts:", len(contexts))
        print("References:", len(references))
        print("Candidates:", len(candidates))

        for context_id in sorted(context_ids):

            context = context_index[context_id]
            reference = reference_index[context_id]

            reference_ids = parse_ids(
                reference["reference_ledger_ids"]
            )

            reference_type = reference["reference_type"]

            totals_by_type[reference_type] += 1

            group = candidate_groups.get(context_id)

            group_rows = (
                list(group.itertuples(index=False))
                if group is not None
                else []
            )

            # Check ranks within each context.

            ranks = [
                int(row.heuristic_rank)
                for row in group_rows
            ]

            if ranks != list(
                range(1, len(group_rows) + 1)
            ):
                raise ValueError(
                    "Invalid candidate ranks."
                )

            candidate_sets = []

            for row in group_rows:

                candidate_ids = parse_ids(
                    row.ledger_ids
                )

                if not candidate_ids.issubset(
                    ledger_index.keys()
                ):
                    raise ValueError(
                        "Unknown candidate ledger."
                    )

                candidate_sets.append(
                    (row, candidate_ids)
                )

            # Find exact historical reference set.
            # Partial overlap is not a positive label.

            exact_hits = [
                row for row, ids in candidate_sets
                if ids == reference_ids
            ]

            if len(exact_hits) > 1:
                raise ValueError(
                    "Duplicate reference candidates."
                )

            reference_found = bool(exact_hits)

            reference_rank = (
                int(exact_hits[0].heuristic_rank)
                if reference_found
                else None
            )

            if reference_found:

                covered_contexts += 1

                coverage_by_type[
                    reference_type
                ] += 1

                reciprocal_rank_sum += (
                    1 / reference_rank
                )

                if reference_rank <= 5:
                    top5_reference_hits += 1

                if reference_rank <= 3:
                    top3_reference_hits += 1

            # Draft labels are historical comparisons.
            # They are not verified accounting labels.

            context_label_counts = Counter()

            for row, candidate_ids in candidate_sets:

                amount_gap = Decimal(
                    row.amount_difference
                )

                relative_gap = (
                    Decimal(
                        row.relative_amount_difference
                    )
                    if row.relative_amount_difference
                    else None
                )

                date_gap = float(
                    row.date_difference_days
                )

                overlap = len(
                    candidate_ids & reference_ids
                )

                exact_reference = (
                    candidate_ids == reference_ids
                )

                hard_negative_candidate = False

                if exact_reference:

                    draft_status = (
                        "HISTORICAL_POSITIVE_CANDIDATE"
                    )

                    draft_label = 1

                elif not reference_found:

                    draft_status = (
                        "UNKNOWN_REFERENCE_NOT_IN_POOL"
                    )

                    draft_label = pd.NA

                elif overlap > 0:

                    draft_status = (
                        "UNKNOWN_PARTIAL_REFERENCE"
                    )

                    draft_label = pd.NA

                else:

                    # A different candidate may still
                    # be a valid alternative.
                    # Do not assign verified negatives.

                    draft_label = pd.NA

                    hard_negative_candidate = (
                        amount_gap == 0
                        or (
                            relative_gap is not None
                            and relative_gap <= hard_ratio
                            and date_gap
                            <= args.hard_date_days
                        )
                    )

                    draft_status = (
                        "HARD_NEGATIVE_REVIEW_CANDIDATE"
                        if hard_negative_candidate
                        else "NEGATIVE_REVIEW_CANDIDATE"
                    )

                label_counts[draft_status] += 1

                context_label_counts[
                    draft_status
                ] += 1

                label_rows.append({
                    "source": "BenchRec",
                    "context_id": context_id,
                    "candidate_id": row.candidate_id,
                    "candidate_type": row.candidate_type,
                    "draft_reference_label": draft_label,
                    "draft_label_status": draft_status,
                    "historical_reference_overlap": overlap,
                    "hard_negative_candidate": (
                        hard_negative_candidate
                    ),
                    "review_status": "PENDING",
                    "relevance_label": pd.NA,
                    "is_hard_negative": pd.NA
                })

            # Diagnose missed reference sets.

            miss_reasons = []

            if not reference_found:

                if not group_rows:
                    miss_reasons.append("EMPTY_POOL")

                if len(reference_ids) > 3:
                    miss_reasons.append(
                        "GROUP_SIZE_EXCEEDS_LIMIT"
                    )

                bank_date = pd.to_datetime(
                    context["transaction_date"],
                    errors="coerce",
                    utc=True
                )

                cutoff = pd.to_datetime(
                    context["provisional_cutoff"],
                    errors="coerce",
                    utc=True
                )

                for ledger_id in reference_ids:

                    item = ledger_index.get(
                        ledger_id
                    )

                    if item is None:

                        miss_reasons.append(
                            "REFERENCE_LEDGER_MISSING"
                        )

                        continue

                    value_date = item[
                        "parsed_value_date"
                    ]

                    import_date = item[
                        "parsed_import_date"
                    ]

                    if (
                        item["currency"].strip().upper()
                        != context[
                            "bank_currency"
                        ].strip().upper()
                    ):
                        miss_reasons.append(
                            "CURRENCY_FILTER"
                        )

                    if (
                        pd.isna(value_date)
                        or pd.isna(import_date)
                        or pd.isna(bank_date)
                        or pd.isna(cutoff)
                    ):

                        miss_reasons.append(
                            "INVALID_DATE"
                        )

                        continue

                    if import_date > cutoff:

                        miss_reasons.append(
                            "CUTOFF_FILTER"
                        )

                    if value_date > bank_date:

                        miss_reasons.append(
                            "FUTURE_VALUE_DATE_FILTER"
                        )

                    if (
                        value_date
                        < bank_date
                        - pd.Timedelta(days=30)
                    ):

                        miss_reasons.append(
                            "OUTSIDE_30_DAY_WINDOW"
                        )

                if not miss_reasons:

                    miss_reasons.append(
                        "POOL_LIMIT_OR_SEARCH_RESTRICTION"
                    )

            miss_reasons = sorted(
                set(miss_reasons)
            )

            miss_counts.update(miss_reasons)

            coverage_rows.append({
                "source": "BenchRec",
                "context_id": context_id,
                "reference_type": reference_type,
                "reference_ledger_count": len(
                    reference_ids
                ),
                "candidate_count": len(group_rows),
                "reference_found": reference_found,
                "reference_rank": reference_rank,
                "miss_reasons": "|".join(
                    miss_reasons
                ),
                "positive_reference_candidates": (
                    context_label_counts[
                        "HISTORICAL_POSITIVE_CANDIDATE"
                    ]
                ),
                "negative_review_candidates": (
                    context_label_counts[
                        "NEGATIVE_REVIEW_CANDIDATE"
                    ]
                ),
                "hard_negative_review_candidates": (
                    context_label_counts[
                        "HARD_NEGATIVE_REVIEW_CANDIDATE"
                    ]
                ),
                "review_status": "PENDING"
            })

        labels = pd.DataFrame(label_rows)

        coverage = pd.DataFrame(
            coverage_rows
        )

        if len(labels) != len(candidates):
            raise ValueError(
                "Candidate/label count mismatch."
            )

        if len(coverage) != len(contexts):
            raise ValueError(
                "Coverage/context count mismatch."
            )

        if labels["candidate_id"].duplicated().any():
            raise ValueError("Duplicate label rows.")

        if labels["relevance_label"].notna().any():
            raise ValueError(
                "Unexpected verified labels."
            )

        negative_review = label_counts[
            "NEGATIVE_REVIEW_CANDIDATE"
        ]

        hard_review = label_counts[
            "HARD_NEGATIVE_REVIEW_CANDIDATE"
        ]

        total_negative_review = (
            negative_review + hard_review
        )

        type_results = []

        for reference_type, total in sorted(
            totals_by_type.items()
        ):

            found = coverage_by_type[
                reference_type
            ]

            type_results.append({
                "reference_type": reference_type,
                "total_contexts": total,
                "reference_found": found,
                "coverage_percent": percentage(
                    found, total
                )
            })

        summary = {
            "source": "BenchRec",
            "status": "DRAFT_PENDING_G0",
            "total_contexts": len(contexts),
            "total_candidates": len(candidates),
            "reference_found_contexts": covered_contexts,
            "reference_missing_contexts": (
                len(contexts) - covered_contexts
            ),
            "reference_coverage_percent": percentage(
                covered_contexts, len(contexts)
            ),
            "reference_hit_at_3_percent": percentage(
                top3_reference_hits, len(contexts)
            ),
            "reference_hit_at_5_percent": percentage(
                top5_reference_hits, len(contexts)
            ),
            "exploratory_reference_mrr": (
                reciprocal_rank_sum / len(contexts)
            ),
            "coverage_by_reference_type": type_results,
            "draft_label_distribution": dict(
                label_counts
            ),
            "negative_review_candidates": negative_review,
            "hard_negative_review_candidates": hard_review,
            "hard_negative_review_percent": percentage(
                hard_review, total_negative_review
            ),
            "hard_negative_rule": {
                "exact_amount": True,
                "relative_amount_threshold": str(
                    hard_ratio
                ),
                "date_threshold_days": (
                    args.hard_date_days
                )
            },
            "reference_miss_reasons": dict(
                miss_counts
            ),
            "verified_positive_labels": 0,
            "verified_negative_labels": 0,
            "verified_hard_negatives": 0,
            "official_test_evaluation": False,
            "official_training_split": False,
            "open_balance_verified": False,
            "official_cutoff_verified": False
        }

        labels_path = (
            prepared / "draft_candidate_label_audit.csv"
        )

        coverage_path = (
            prepared / "candidate_reference_coverage.csv"
        )

        report_path = (
            reports / "candidate_coverage_summary.json"
        )

        labels.to_csv(
            labels_path,
            index=False,
            encoding="utf-8-sig"
        )

        coverage.to_csv(
            coverage_path,
            index=False,
            encoding="utf-8-sig"
        )

        report_path.write_text(
            json.dumps(
                summary,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            ),
            encoding="utf-8"
        )

        print("\n2. REFERENCE COVERAGE")

        for key in [
            "reference_found_contexts",
            "reference_missing_contexts",
            "reference_coverage_percent",
            "reference_hit_at_3_percent",
            "reference_hit_at_5_percent",
            "exploratory_reference_mrr"
        ]:

            print(f"{key}: {summary[key]}")

        print("\n3. COVERAGE BY REFERENCE TYPE")

        for item in type_results:

            print(
                f"{item['reference_type']}: "
                f"{item['reference_found']}/"
                f"{item['total_contexts']} "
                f"({item['coverage_percent']}%)"
            )

        print("\n4. DRAFT LABEL DISTRIBUTION")

        for key, value in label_counts.most_common():
            print(f"{key}: {value}")

        print("\n5. HARD NEGATIVE REVIEW")

        print(
            "Negative review candidates:",
            negative_review
        )

        print(
            "Hard negative review candidates:",
            hard_review
        )

        print(
            "Hard negative review percent:",
            summary["hard_negative_review_percent"]
        )

        print("\n6. REFERENCE MISS REASONS")

        for key, value in miss_counts.most_common():
            print(f"{key}: {value}")

        print("\n7. OUTPUT FILES")
        print(labels_path)
        print(coverage_path)
        print(report_path)

        print("\n" + "=" * 65)
        print("CANDIDATE COVERAGE AUDIT COMPLETED")
        print("Verified positive labels: 0")
        print("Verified negative labels: 0")
        print("Verified hard negatives: 0")
        print("No raw data modified.")
        print("No model training performed.")
        print("Status: DRAFT_PENDING_G0")
        print("=" * 65)


    main()


def run_diagnose_group_candidate_misses():
    import argparse
    import json
    from collections import Counter
    from decimal import Decimal
    from itertools import combinations
    from pathlib import Path

    import pandas as pd


    def read_csv(path):
        return pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False,
            low_memory=False
        )


    def main():

        parser = argparse.ArgumentParser()
        parser.add_argument("--data-root", required=True)
        args = parser.parse_args()

        base = Path(args.data_root) / "BenchRec"
        prepared = base / "candidate_preparation"
        reports = base / "reports"

        reports.mkdir(parents=True, exist_ok=True)

        contexts = read_csv(
            prepared / "draft_contexts.csv"
        )

        references = read_csv(
            prepared / "draft_context_references.csv"
        )

        coverage = read_csv(
            prepared / "candidate_reference_coverage.csv"
        )

        ledger = read_csv(
            base / "transformed"
            / "benchrec_train_side_a.csv"
        )

        config = json.loads(
            (
                reports / "candidate_generation_summary.json"
            ).read_text(encoding="utf-8")
        )["configuration"]

        window_days = config["window_days"]
        pool_size = config["group_pool_size"]
        max_group = config["max_group"]
        group_sizes = config["group_sizes"]

        ledger["parsed_amount"] = ledger[
            "amount"
        ].map(Decimal)

        ledger["parsed_value_date"] = pd.to_datetime(
            ledger["value_date"],
            format="mixed",
            errors="coerce",
            utc=True
        )

        ledger["parsed_import_date"] = pd.to_datetime(
            ledger["import_date"],
            format="mixed",
            errors="coerce",
            utc=True
        )

        ledger["currency"] = (
            ledger["currency"].str.strip().str.upper()
        )

        context_index = contexts.set_index(
            "context_id"
        ).to_dict("index")

        reference_index = references.set_index(
            "context_id"
        ).to_dict("index")

        missed = coverage[
            (
                coverage["reference_found"]
                .str.lower() == "false"
            )
            & (
                coverage["reference_type"]
                == "ONE_TO_MANY"
            )
        ]

        results = []
        reasons = Counter()

        print("=" * 65)
        print("GROUP CANDIDATE MISS DIAGNOSTIC")
        print("=" * 65)

        print("\n1. INPUT OVERVIEW")
        print("Missed group contexts:", len(missed))
        print("Date window:", window_days)
        print("Group pool size:", pool_size)
        print("Maximum group candidates:", max_group)

        for row in missed.itertuples(index=False):

            context_id = row.context_id

            context = context_index[context_id]
            reference = reference_index[context_id]

            reference_ids = set(
                json.loads(
                    reference["reference_ledger_ids"]
                )
            )

            bank_amount = Decimal(
                context["bank_amount"]
            )

            bank_date = pd.to_datetime(
                context["transaction_date"],
                utc=True
            )

            cutoff = pd.to_datetime(
                context["provisional_cutoff"],
                utc=True
            )

            currency = (
                context["bank_currency"]
                .strip()
                .upper()
            )

            earliest_date = (
                bank_date
                - pd.Timedelta(days=window_days)
            )

            eligible = ledger.loc[
                (ledger["currency"] == currency)
                & (
                    ledger["parsed_import_date"]
                    <= cutoff
                )
                & (
                    ledger["parsed_value_date"]
                    <= bank_date
                )
                & (
                    ledger["parsed_value_date"]
                    >= earliest_date
                )
            ].copy()

            eligible_ids = set(
                eligible["transaction_id"]
            )

            eligible["amount_gap"] = eligible[
                "parsed_amount"
            ].map(
                lambda amount: abs(
                    bank_amount - amount
                )
            )

            eligible["date_gap"] = (
                bank_date
                - eligible["parsed_value_date"]
            ).dt.total_seconds()

            eligible = eligible.sort_values(
                [
                    "amount_gap",
                    "date_gap",
                    "transaction_id"
                ]
            )

            group_eligible = eligible.loc[
                eligible["parsed_amount"].map(
                    lambda amount: (
                        amount != 0
                        and bank_amount != 0
                        and amount * bank_amount > 0
                        and abs(amount) <= abs(bank_amount)
                    )
                )
            ]

            group_eligible_ids = set(
                group_eligible["transaction_id"]
            )

            pool = group_eligible.head(pool_size)

            pool_ids = set(
                pool["transaction_id"]
            )

            positions = {
                ledger_id: index
                for index, ledger_id in enumerate(
                    group_eligible["transaction_id"],
                    start=1
                )
            }

            reference_positions = [
                positions.get(ledger_id)
                for ledger_id in sorted(reference_ids)
            ]

            reference_group_rank = None

            if not reference_ids.issubset(eligible_ids):

                reason = "BASE_FILTER_EXCLUSION"

            elif len(reference_ids) not in group_sizes:

                reason = "GROUP_SIZE_LIMIT"

            elif not reference_ids.issubset(
                group_eligible_ids
            ):

                reason = "SIGN_OR_AMOUNT_FILTER"

            elif not reference_ids.issubset(pool_ids):

                reason = "TOP_LEDGER_POOL_LIMIT"

            else:

                # Reproduce the original group search
                # and its deterministic ordering.

                options = []

                pool_rows = list(
                    pool.itertuples(index=False)
                )

                for size in group_sizes:

                    for members in combinations(
                        pool_rows, size
                    ):

                        total = sum(
                            (
                                item.parsed_amount
                                for item in members
                            ),
                            Decimal("0")
                        )

                        gap = abs(
                            bank_amount - total
                        )

                        date_gap = max(
                            (
                                bank_date
                                - item.parsed_value_date
                            ).total_seconds()
                            for item in members
                        )

                        member_ids = tuple(
                            sorted(
                                item.transaction_id
                                for item in members
                            )
                        )

                        options.append(
                            (gap, date_gap, member_ids)
                        )

                options.sort()

                for rank, option in enumerate(
                    options, start=1
                ):

                    if set(option[2]) == reference_ids:

                        reference_group_rank = rank
                        break

                if reference_group_rank is None:

                    reason = "GROUP_SEARCH_MISS"

                elif reference_group_rank > max_group:

                    reason = "TOP_GROUP_LIMIT"

                else:

                    reason = "UNEXPECTED_POOL_MISMATCH"

            reasons[reason] += 1

            results.append({
                "source": "BenchRec",
                "context_id": context_id,
                "reference_ledger_count": len(
                    reference_ids
                ),
                "eligible_ledger_count": len(
                    eligible
                ),
                "group_eligible_count": len(
                    group_eligible
                ),
                "reference_members_after_base_filter": len(
                    reference_ids & eligible_ids
                ),
                "reference_members_after_group_filter": len(
                    reference_ids & group_eligible_ids
                ),
                "reference_members_in_top_pool": len(
                    reference_ids & pool_ids
                ),
                "reference_member_positions": json.dumps(
                    reference_positions
                ),
                "reference_group_rank": reference_group_rank,
                "primary_miss_reason": reason,
                "review_status": "PENDING"
            })

        result = pd.DataFrame(results)

        if len(result) != len(missed):
            raise ValueError("Unexpected result count.")

        summary = {
            "source": "BenchRec",
            "status": "DRAFT_PENDING_G0",
            "missed_group_contexts": len(missed),
            "generation_configuration": config,
            "primary_miss_reasons": dict(reasons),
            "candidate_pool_modified": False,
            "verified_labels_generated": 0
        }

        output_path = (
            prepared / "group_candidate_miss_audit.csv"
        )

        report_path = (
            reports / "group_candidate_miss_summary.json"
        )

        result.to_csv(
            output_path,
            index=False,
            encoding="utf-8-sig"
        )

        report_path.write_text(
            json.dumps(
                summary,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        print("\n2. PRIMARY MISS REASONS")

        for reason, count in reasons.most_common():

            percent = (
                count / len(missed) * 100
                if len(missed)
                else 0
            )

            print(
                f"{reason}: {count} "
                f"({percent:.2f}%)"
            )

        print("\n3. REFERENCE MEMBER POSITIONS")

        valid_positions = []

        for item in results:

            positions = json.loads(
                item["reference_member_positions"]
            )

            valid_positions.extend(
                value for value in positions
                if value is not None
            )

        if valid_positions:

            stats = pd.Series(valid_positions)

            print("Minimum:", stats.min())
            print("Median:", stats.median())
            print("Maximum:", stats.max())

        print("\n4. OUTPUT FILES")
        print(output_path)
        print(report_path)

        print("\n" + "=" * 65)
        print("GROUP MISS DIAGNOSTIC COMPLETED")
        print("Candidate pool modified: False")
        print("No raw data modified.")
        print("No verified labels generated.")
        print("Status: DRAFT_PENDING_G0")
        print("=" * 65)


    main()


def run_audit_candidate_coverage_v2():
    import argparse
    import json
    from collections import Counter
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


    def parse_ids(value):

        ids = json.loads(value)

        if not isinstance(ids, list):
            raise ValueError("Invalid ledger ID list.")

        if not ids or len(ids) != len(set(ids)):
            raise ValueError("Empty or duplicate ledger IDs.")

        return frozenset(ids)


    def percentage(value, total):

        return round(
            value / total * 100, 4
        ) if total else 0.0


    def main():

        parser = argparse.ArgumentParser()

        parser.add_argument(
            "--data-root",
            required=True
        )

        parser.add_argument(
            "--hard-amount-ratio",
            default="0.01"
        )

        parser.add_argument(
            "--hard-date-days",
            type=float,
            default=3
        )

        args = parser.parse_args()

        hard_ratio = Decimal(
            args.hard_amount_ratio
        )

        if (
            not hard_ratio.is_finite()
            or hard_ratio < 0
            or args.hard_date_days < 0
        ):
            raise ValueError("Invalid hard-negative settings.")

        base = Path(args.data_root) / "BenchRec"

        prepared = base / "candidate_preparation"
        transformed = base / "transformed"
        reports = base / "reports"

        reports.mkdir(
            parents=True,
            exist_ok=True
        )

        contexts = read_csv(
            prepared / "draft_contexts.csv"
        )

        references = read_csv(
            prepared / "draft_context_references.csv"
        )

        candidates = read_csv(
            prepared / "draft_candidate_pool_v2.csv"
        )

        ledger = read_csv(
            transformed / "benchrec_train_side_a.csv"
        )

        if contexts["context_id"].duplicated().any():
            raise ValueError("Duplicate contexts.")

        if references["context_id"].duplicated().any():
            raise ValueError("Duplicate reference contexts.")

        if candidates["candidate_id"].duplicated().any():
            raise ValueError("Duplicate candidate IDs.")

        if ledger["transaction_id"].duplicated().any():
            raise ValueError("Duplicate ledger IDs.")

        context_ids = set(contexts["context_id"])

        if context_ids != set(references["context_id"]):
            raise ValueError("Context/reference mismatch.")

        if not set(candidates["context_id"]).issubset(
            context_ids
        ):
            raise ValueError("Unknown candidate context.")

        candidates["heuristic_rank"] = pd.to_numeric(
            candidates["heuristic_rank"],
            errors="raise"
        )

        ledger["parsed_value_date"] = pd.to_datetime(
            ledger["value_date"],
            format="mixed",
            errors="coerce",
            utc=True
        )

        ledger["parsed_import_date"] = pd.to_datetime(
            ledger["import_date"],
            format="mixed",
            errors="coerce",
            utc=True
        )

        ledger_index = ledger.set_index(
            "transaction_id"
        ).to_dict("index")

        context_index = contexts.set_index(
            "context_id"
        ).to_dict("index")

        reference_index = references.set_index(
            "context_id"
        ).to_dict("index")

        candidate_groups = {
            context_id: group.sort_values(
                "heuristic_rank"
            )
            for context_id, group in
            candidates.groupby("context_id")
        }

        label_rows = []
        coverage_rows = []

        coverage_by_type = Counter()
        totals_by_type = Counter()
        label_counts = Counter()
        miss_counts = Counter()

        covered_contexts = 0
        top5_reference_hits = 0
        top3_reference_hits = 0
        reciprocal_rank_sum = 0.0

        print("=" * 65)
        print("BENCHREC CANDIDATE COVERAGE AUDIT V2")
        print("=" * 65)

        print("\n1. INPUT OVERVIEW")
        print("Contexts:", len(contexts))
        print("References:", len(references))
        print("Candidates:", len(candidates))

        for context_id in sorted(context_ids):

            context = context_index[context_id]
            reference = reference_index[context_id]

            reference_ids = parse_ids(
                reference["reference_ledger_ids"]
            )

            reference_type = reference["reference_type"]

            totals_by_type[reference_type] += 1

            group = candidate_groups.get(context_id)

            group_rows = (
                list(group.itertuples(index=False))
                if group is not None
                else []
            )

            # Check ranks within each context.

            ranks = [
                int(row.heuristic_rank)
                for row in group_rows
            ]

            if ranks != list(
                range(1, len(group_rows) + 1)
            ):
                raise ValueError(
                    "Invalid candidate ranks."
                )

            candidate_sets = []

            for row in group_rows:

                candidate_ids = parse_ids(
                    row.ledger_ids
                )

                if not candidate_ids.issubset(
                    ledger_index.keys()
                ):
                    raise ValueError(
                        "Unknown candidate ledger."
                    )

                candidate_sets.append(
                    (row, candidate_ids)
                )

            # Find exact historical reference set.
            # Partial overlap is not a positive label.

            exact_hits = [
                row for row, ids in candidate_sets
                if ids == reference_ids
            ]

            if len(exact_hits) > 1:
                raise ValueError(
                    "Duplicate reference candidates."
                )

            reference_found = bool(exact_hits)

            reference_rank = (
                int(exact_hits[0].heuristic_rank)
                if reference_found
                else None
            )

            if reference_found:

                covered_contexts += 1

                coverage_by_type[
                    reference_type
                ] += 1

                reciprocal_rank_sum += (
                    1 / reference_rank
                )

                if reference_rank <= 5:
                    top5_reference_hits += 1

                if reference_rank <= 3:
                    top3_reference_hits += 1

            # Draft labels are historical comparisons.
            # They are not verified accounting labels.

            context_label_counts = Counter()

            for row, candidate_ids in candidate_sets:

                amount_gap = Decimal(
                    row.amount_difference
                )

                relative_gap = (
                    Decimal(
                        row.relative_amount_difference
                    )
                    if row.relative_amount_difference
                    else None
                )

                date_gap = float(
                    row.date_difference_days
                )

                overlap = len(
                    candidate_ids & reference_ids
                )

                exact_reference = (
                    candidate_ids == reference_ids
                )

                hard_negative_candidate = False

                if exact_reference:

                    draft_status = (
                        "HISTORICAL_POSITIVE_CANDIDATE"
                    )

                    draft_label = 1

                elif not reference_found:

                    draft_status = (
                        "UNKNOWN_REFERENCE_NOT_IN_POOL"
                    )

                    draft_label = pd.NA

                elif overlap > 0:

                    draft_status = (
                        "UNKNOWN_PARTIAL_REFERENCE"
                    )

                    draft_label = pd.NA

                else:

                    # A different candidate may still
                    # be a valid alternative.
                    # Do not assign verified negatives.

                    draft_label = pd.NA

                    hard_negative_candidate = (
                        amount_gap == 0
                        or (
                            relative_gap is not None
                            and relative_gap <= hard_ratio
                            and date_gap
                            <= args.hard_date_days
                        )
                    )

                    draft_status = (
                        "HARD_NEGATIVE_REVIEW_CANDIDATE"
                        if hard_negative_candidate
                        else "NEGATIVE_REVIEW_CANDIDATE"
                    )

                label_counts[draft_status] += 1

                context_label_counts[
                    draft_status
                ] += 1

                label_rows.append({
                    "source": "BenchRec",
                    "context_id": context_id,
                    "candidate_id": row.candidate_id,
                    "candidate_type": row.candidate_type,
                    "draft_reference_label": draft_label,
                    "draft_label_status": draft_status,
                    "historical_reference_overlap": overlap,
                    "hard_negative_candidate": (
                        hard_negative_candidate
                    ),
                    "review_status": "PENDING",
                    "relevance_label": pd.NA,
                    "is_hard_negative": pd.NA
                })

            # Diagnose missed reference sets.

            miss_reasons = []

            if not reference_found:

                if not group_rows:
                    miss_reasons.append("EMPTY_POOL")

                if len(reference_ids) > 3:
                    miss_reasons.append(
                        "GROUP_SIZE_EXCEEDS_LIMIT"
                    )

                bank_date = pd.to_datetime(
                    context["transaction_date"],
                    errors="coerce",
                    utc=True
                )

                cutoff = pd.to_datetime(
                    context["provisional_cutoff"],
                    errors="coerce",
                    utc=True
                )

                for ledger_id in reference_ids:

                    item = ledger_index.get(
                        ledger_id
                    )

                    if item is None:

                        miss_reasons.append(
                            "REFERENCE_LEDGER_MISSING"
                        )

                        continue

                    value_date = item[
                        "parsed_value_date"
                    ]

                    import_date = item[
                        "parsed_import_date"
                    ]

                    if (
                        item["currency"].strip().upper()
                        != context[
                            "bank_currency"
                        ].strip().upper()
                    ):
                        miss_reasons.append(
                            "CURRENCY_FILTER"
                        )

                    if (
                        pd.isna(value_date)
                        or pd.isna(import_date)
                        or pd.isna(bank_date)
                        or pd.isna(cutoff)
                    ):

                        miss_reasons.append(
                            "INVALID_DATE"
                        )

                        continue

                    if import_date > cutoff:

                        miss_reasons.append(
                            "CUTOFF_FILTER"
                        )

                    if value_date > bank_date:

                        miss_reasons.append(
                            "FUTURE_VALUE_DATE_FILTER"
                        )

                    if (
                        value_date
                        < bank_date
                        - pd.Timedelta(days=30)
                    ):

                        miss_reasons.append(
                            "OUTSIDE_30_DAY_WINDOW"
                        )

                if not miss_reasons:

                    miss_reasons.append(
                        "POOL_LIMIT_OR_SEARCH_RESTRICTION"
                    )

            miss_reasons = sorted(
                set(miss_reasons)
            )

            miss_counts.update(miss_reasons)

            coverage_rows.append({
                "source": "BenchRec",
                "context_id": context_id,
                "reference_type": reference_type,
                "reference_ledger_count": len(
                    reference_ids
                ),
                "candidate_count": len(group_rows),
                "reference_found": reference_found,
                "reference_rank": reference_rank,
                "miss_reasons": "|".join(
                    miss_reasons
                ),
                "positive_reference_candidates": (
                    context_label_counts[
                        "HISTORICAL_POSITIVE_CANDIDATE"
                    ]
                ),
                "negative_review_candidates": (
                    context_label_counts[
                        "NEGATIVE_REVIEW_CANDIDATE"
                    ]
                ),
                "hard_negative_review_candidates": (
                    context_label_counts[
                        "HARD_NEGATIVE_REVIEW_CANDIDATE"
                    ]
                ),
                "review_status": "PENDING"
            })

        labels = pd.DataFrame(label_rows)

        coverage = pd.DataFrame(
            coverage_rows
        )

        if len(labels) != len(candidates):
            raise ValueError(
                "Candidate/label count mismatch."
            )

        if len(coverage) != len(contexts):
            raise ValueError(
                "Coverage/context count mismatch."
            )

        if labels["candidate_id"].duplicated().any():
            raise ValueError("Duplicate label rows.")

        if labels["relevance_label"].notna().any():
            raise ValueError(
                "Unexpected verified labels."
            )

        negative_review = label_counts[
            "NEGATIVE_REVIEW_CANDIDATE"
        ]

        hard_review = label_counts[
            "HARD_NEGATIVE_REVIEW_CANDIDATE"
        ]

        total_negative_review = (
            negative_review + hard_review
        )

        type_results = []

        for reference_type, total in sorted(
            totals_by_type.items()
        ):

            found = coverage_by_type[
                reference_type
            ]

            type_results.append({
                "reference_type": reference_type,
                "total_contexts": total,
                "reference_found": found,
                "coverage_percent": percentage(
                    found, total
                )
            })

        summary = {
            "source": "BenchRec",
            "status": "DRAFT_PENDING_G0",
            "total_contexts": len(contexts),
            "total_candidates": len(candidates),
            "reference_found_contexts": covered_contexts,
            "reference_missing_contexts": (
                len(contexts) - covered_contexts
            ),
            "reference_coverage_percent": percentage(
                covered_contexts, len(contexts)
            ),
            "reference_hit_at_3_percent": percentage(
                top3_reference_hits, len(contexts)
            ),
            "reference_hit_at_5_percent": percentage(
                top5_reference_hits, len(contexts)
            ),
            "exploratory_reference_mrr": (
                reciprocal_rank_sum / len(contexts)
            ),
            "coverage_by_reference_type": type_results,
            "draft_label_distribution": dict(
                label_counts
            ),
            "negative_review_candidates": negative_review,
            "hard_negative_review_candidates": hard_review,
            "hard_negative_review_percent": percentage(
                hard_review, total_negative_review
            ),
            "hard_negative_rule": {
                "exact_amount": True,
                "relative_amount_threshold": str(
                    hard_ratio
                ),
                "date_threshold_days": (
                    args.hard_date_days
                )
            },
            "reference_miss_reasons": dict(
                miss_counts
            ),
            "verified_positive_labels": 0,
            "verified_negative_labels": 0,
            "verified_hard_negatives": 0,
            "official_test_evaluation": False,
            "official_training_split": False,
            "open_balance_verified": False,
            "official_cutoff_verified": False
        }

        labels_path = (
            prepared / "draft_candidate_label_audit_v2.csv"
        )

        coverage_path = (
            prepared / "candidate_reference_coverage_v2.csv"
        )

        report_path = (
            reports / "candidate_coverage_v2_summary.json"
        )

        labels.to_csv(
            labels_path,
            index=False,
            encoding="utf-8-sig"
        )

        coverage.to_csv(
            coverage_path,
            index=False,
            encoding="utf-8-sig"
        )

        report_path.write_text(
            json.dumps(
                summary,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            ),
            encoding="utf-8"
        )

        print("\n2. REFERENCE COVERAGE")

        for key in [
            "reference_found_contexts",
            "reference_missing_contexts",
            "reference_coverage_percent",
            "reference_hit_at_3_percent",
            "reference_hit_at_5_percent",
            "exploratory_reference_mrr"
        ]:

            print(f"{key}: {summary[key]}")

        print("\n3. COVERAGE BY REFERENCE TYPE")

        for item in type_results:

            print(
                f"{item['reference_type']}: "
                f"{item['reference_found']}/"
                f"{item['total_contexts']} "
                f"({item['coverage_percent']}%)"
            )

        print("\n4. DRAFT LABEL DISTRIBUTION")

        for key, value in label_counts.most_common():
            print(f"{key}: {value}")

        print("\n5. HARD NEGATIVE REVIEW")

        print(
            "Negative review candidates:",
            negative_review
        )

        print(
            "Hard negative review candidates:",
            hard_review
        )

        print(
            "Hard negative review percent:",
            summary["hard_negative_review_percent"]
        )

        print("\n6. REFERENCE MISS REASONS")

        for key, value in miss_counts.most_common():
            print(f"{key}: {value}")

        print("\n7. OUTPUT FILES")
        print(labels_path)
        print(coverage_path)
        print(report_path)

        print("\n" + "=" * 65)
        print("CANDIDATE COVERAGE AUDIT COMPLETED")
        print("Verified positive labels: 0")
        print("Verified negative labels: 0")
        print("Verified hard negatives: 0")
        print("No raw data modified.")
        print("No model training performed.")
        print("Status: DRAFT_PENDING_G0")
        print("=" * 65)


    main()


def run_audit_moteml_candidates(partitioned=False):
    """Compare the frozen exploratory pool with historical invoice references."""
    import argparse
    import json
    import re
    import hashlib
    from itertools import combinations
    from collections import Counter, defaultdict
    from decimal import Decimal
    from pathlib import Path

    import pandas as pd

    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--hard-amount-ratio', default='0.01')
    parser.add_argument('--hard-date-days', type=int, default=3)
    args = parser.parse_args()
    ratio = Decimal(args.hard_amount_ratio)
    if not ratio.is_finite() or ratio < 0 or args.hard_date_days < 0:
        parser.error('Invalid hard-negative thresholds')
    base = args.data_root / 'MoteML'
    prepared, transformed, reports = (base / name for name in ('candidate_preparation', 'transformed', 'reports'))

    def read(path, key):
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        if frame[key].str.strip().eq('').any() or frame[key].duplicated().any():
            raise ValueError(f'Missing or duplicate {key}: {path.name}')
        return frame

    def normalize(value):
        return re.sub(r'\s*&\s*', '&', ' '.join(value.upper().split()))

    contexts = read(prepared / 'draft_contexts.csv', 'context_id')
    context_path = prepared / 'draft_contexts.csv'
    partition = base / 'splits' / 'week2_source_partition'
    if partitioned:
        prepared = reports = partition / 'candidates'
    pool = read(prepared / 'draft_candidate_pool.csv', 'candidate_id')
    refs = read(transformed / 'matching_references.csv', 'context_id')
    ledger = read(transformed / 'ledger_invoices.csv', 'ledger_id')
    generation_path = reports / 'candidate_generation_summary.json'
    generation = json.loads(generation_path.read_text(encoding='utf-8'))
    config = generation['configuration']
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    context_split, ledger_split = {}, {}
    split_names = ('draft_train', 'draft_validation', 'draft_test')
    input_hashes = {}
    if partitioned:
        metadata_path = partition / 'split_metadata.json'
        metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
        if not metadata['source_partition_feasible'] or metadata['total_detected_overlap'] != 0:
            raise ValueError('Source partition not feasible')
        paths = {'context_assignments': partition / 'context_assignments.csv',
                 'ledger_assignments': partition / 'ledger_assignments.csv',
                 'partition_metadata': metadata_path, 'contexts': context_path,
                 'ledger': transformed / 'ledger_invoices.csv',
                 'bank': transformed / 'bank_transactions.csv'}
        for name, path in paths.items():
            if digest(path) != generation['input_sha256'][name]:
                raise ValueError(f'Generation input checksum mismatch: {name}')
            input_hashes[name] = digest(path)
        for name, path in [('references', transformed / 'matching_references.csv'),
                           ('payments', transformed / 'payment_references.csv')]:
            if digest(path) != metadata['input_sha256'][name]:
                raise ValueError(f'Source checksum mismatch: {name}')
            input_hashes[name] = digest(path)
        for name in ('draft_candidate_pool.csv', 'candidate_context_statistics.csv', 'candidate_leakage_report.csv'):
            if digest(prepared / name) != generation['output_sha256'][name]:
                raise ValueError(f'Generation output checksum mismatch: {name}')
            input_hashes[name] = digest(prepared / name)
        input_hashes['generation_summary'] = digest(generation_path)
        for name, key, frame, mapping in [('context_assignments', 'context_id', contexts, context_split),
                                           ('ledger_assignments', 'ledger_id', ledger, ledger_split)]:
            assignments = read(paths[name], key)
            if digest(paths[name]) != metadata['output_sha256'][name]:
                raise ValueError(f'Partition checksum mismatch: {name}')
            if set(assignments[key]) != set(frame[key]) or not assignments.split.isin(split_names).all():
                raise ValueError(f'Invalid assignments: {name}')
            if not assignments.set_index(key).region.sort_index().equals(frame.set_index(key).region.sort_index()):
                raise ValueError(f'Assignment region mismatch: {name}')
            mapping.update(zip(assignments[key], assignments.split))
        if set(context_split.values()) != set(split_names) or set(ledger_split.values()) != set(split_names):
            raise ValueError('Empty source partition')
        if len(pool) != generation['candidate_objects'] or len(contexts) != generation['total_contexts']:
            raise ValueError('Generation count mismatch')
        if not pool.split.eq(pool.context_id.map(context_split)).all():
            raise ValueError('Candidate context split mismatch')
    used = defaultdict(set)
    if contexts.empty or set(contexts.context_id) != set(refs.context_id) or not set(pool.context_id) <= set(contexts.context_id):
        raise ValueError('Context/reference/pool mismatch')
    ref_index = refs.set_index('context_id').to_dict('index')
    ledger_index = ledger.set_index('ledger_id').to_dict('index')
    lookup = defaultdict(list)
    for row in ledger.itertuples(index=False):
        lookup[(row.region, normalize(row.vendor), row.invoice_id)].append(row.ledger_id)
    if any(len(ids) > 1 for ids in lookup.values()):
        raise ValueError('Normalized invoice key collision')
    pool['heuristic_rank'] = pool.heuristic_rank.map(int)
    groups = {key: list(group.sort_values('heuristic_rank').itertuples(index=False)) for key, group in pool.groupby('context_id')}
    labels, coverage = [], []
    counts, misses, totals, hits = Counter(), Counter(), Counter(), Counter()
    resolved = normalized = found = hit3 = hit5 = negative_refs = negative_misses = 0
    reciprocal = 0.0
    for ctx in contexts.itertuples(index=False):
        ref = ref_index[ctx.context_id]
        if ref['region'] != ctx.region:
            raise ValueError('Reference region mismatch')
        invoice_ids = [x.strip() for x in ref['reference_invoice_ids'].split(';')]
        keys = [lookup.get((ctx.region, normalize(ref['reference_vendor']), x), []) for x in invoice_ids]
        valid = bool(invoice_ids) and all(invoice_ids) and len(set(invoice_ids)) == len(invoice_ids) and all(len(x) == 1 for x in keys)
        reference_ids = set(x[0] for x in keys) if valid else set()
        if partitioned and valid and any(ledger_split[x] != context_split[ctx.context_id] for x in reference_ids):
            raise ValueError('Cross-split reference ledger')
        alias = valid and any(ledger_index[x]['vendor'] != ref['reference_vendor'] for x in reference_ids)
        normalized += int(alias)
        resolved += int(valid)
        kind = 'ONE_TO_ONE' if len(invoice_ids) == 1 else 'ONE_TO_MANY'
        totals[kind] += 1
        rows = groups.get(ctx.context_id, [])
        if [r.heuristic_rank for r in rows] != list(range(1, len(rows)+1)):
            raise ValueError('Invalid candidate ranks')
        sets = []
        seen = set()
        for row in rows:
            ids = json.loads(row.ledger_ids)
            if not isinstance(ids, list) or not ids or len(ids) != len(set(ids)) or not set(ids) <= ledger_index.keys():
                raise ValueError('Invalid candidate ledger IDs')
            if row.region != ctx.region or any(ledger_index[x]['region'] != ctx.region for x in ids):
                raise ValueError('Candidate region mismatch')
            if partitioned:
                split = context_split[ctx.context_id]
                if any(ledger_split[x] != split for x in ids):
                    raise ValueError('Cross-split candidate ledger')
                used[split].update(ids)
            key = frozenset(ids)
            if key in seen:
                raise ValueError('Duplicate candidate group')
            seen.add(key)
            sets.append((row, key))
        rank = next((r.heuristic_rank for r, ids in sets if valid and ids == reference_ids), None)
        reasons = set()
        negative = valid and any(Decimal(ledger_index[x]['recorded_amount']) < 0 for x in reference_ids)
        negative_refs += int(negative)
        if rank is not None:
            found += 1
            hits[kind] += 1
            hit3 += int(rank <= 3)
            hit5 += int(rank <= 5)
            reciprocal += 1 / rank
        else:
            negative_misses += int(negative)
            if not valid:
                reasons.add('UNRESOLVED_REFERENCE')
            else:
                if not rows:
                    reasons.add('EMPTY_POOL')
                if len(reference_ids) > 1 and len(reference_ids) not in config['group_sizes']:
                    reasons.add('GROUP_SIZE_LIMIT')
                cutoff = pd.Timestamp(ctx.provisional_cutoff)
                for lid in reference_ids:
                    item = ledger_index[lid]
                    value = Decimal(item['recorded_amount'])
                    date = pd.to_datetime(item['invoice_date'], errors='coerce')
                    if value <= 0:
                        reasons.add('NONPOSITIVE_AMOUNT_FILTER')
                    if pd.isna(date):
                        reasons.add('INVALID_DATE')
                    elif date > cutoff:
                        reasons.add('FUTURE_INVOICE_FILTER')
                    elif date < cutoff - pd.Timedelta(days=config['window_days']):
                        reasons.add('DATE_WINDOW_FILTER')
                if not reasons:
                    reasons.add('POOL_LIMIT_OR_SEARCH_RESTRICTION')
            misses.update(reasons)
        for row, ids in sets:
            overlap = len(ids & reference_ids)
            hard = False
            draft = None
            if not valid:
                status = 'UNKNOWN_UNRESOLVED_REFERENCE'
            elif ids == reference_ids:
                status, draft = 'HISTORICAL_POSITIVE_CANDIDATE', 1
            elif rank is None:
                status = 'UNKNOWN_REFERENCE_NOT_IN_POOL'
            elif overlap:
                status = 'UNKNOWN_PARTIAL_REFERENCE'
            else:
                gap = Decimal(row.amount_difference)
                relative = Decimal(row.relative_amount_difference)
                hard = gap == 0 or (relative <= ratio and float(row.date_difference_days) <= args.hard_date_days)
                status = 'HARD_NEGATIVE_REVIEW_CANDIDATE' if hard else 'NEGATIVE_REVIEW_CANDIDATE'
            counts[status] += 1
            labels.append(dict(source='MoteML', region=ctx.region, context_id=ctx.context_id, candidate_id=row.candidate_id, candidate_type=row.candidate_type, draft_reference_label=draft, draft_label_status=status, historical_reference_overlap=overlap, hard_negative_candidate=hard, review_status='PENDING', relevance_label=None, is_hard_negative=None))
        coverage.append(dict(source='MoteML', region=ctx.region, context_id=ctx.context_id, reference_type=kind, reference_ledger_count=len(invoice_ids), reference_resolved=valid, normalized_reference=alias, reference_contains_negative_amount=negative, candidate_count=len(rows), reference_found=rank is not None, reference_rank=rank, miss_reasons='|'.join(sorted(reasons)), review_status='PENDING'))
    if len(labels) != len(pool) or len(coverage) != len(contexts):
        raise ValueError('Audit count mismatch')
    n = len(contexts)
    hard = counts['HARD_NEGATIVE_REVIEW_CANDIDATE']
    neg = counts['NEGATIVE_REVIEW_CANDIDATE']
    def percent(a, b):
        return round(100*a/b, 4) if b else None
    summary = dict(source='MoteML', status='DRAFT_PENDING_G0', total_contexts=n, total_candidates=len(pool), resolved_reference_contexts=resolved, normalized_reference_contexts=normalized, unresolved_reference_contexts=n-resolved, reference_found_contexts=found, reference_missing_contexts=n-found, reference_coverage_percent=percent(found,n), reference_hit_at_3_percent=percent(hit3,n), reference_hit_at_5_percent=percent(hit5,n), exploratory_reference_mrr=reciprocal/n, coverage_by_reference_type={k: dict(total=v, found=hits[k], coverage_percent=percent(hits[k],v)) for k,v in totals.items()}, draft_label_distribution=dict(counts), negative_review_candidates=neg, hard_negative_review_candidates=hard, hard_negative_review_percent=percent(hard,hard+neg), hard_negative_rule=dict(relative_amount_threshold=str(ratio), date_threshold_days=args.hard_date_days, exact_amount=True), reference_miss_reasons=dict(misses), reference_contexts_with_negative_amount=negative_refs, missed_reference_contexts_with_negative_amount=negative_misses, verified_positive_labels=0, verified_negative_labels=0, verified_hard_negatives=0, official_test_evaluation=False, official_training_split=False, open_balance_verified=False, official_cutoff_verified=False)
    label_frame = pd.DataFrame(labels)
    coverage_frame = pd.DataFrame(coverage)
    if partitioned:
        for frame in (label_frame, coverage_frame):
            frame['split'] = frame.context_id.map(context_split)
        checks = [{'split_a': a, 'split_b': b, 'overlap_count': len(used[a] & used[b])}
                  for a, b in combinations(split_names, 2)]
        if any(item['overlap_count'] for item in checks):
            raise ValueError('Candidate ledger overlap')
        distribution = []
        for split in split_names:
            c = coverage_frame[coverage_frame.split.eq(split)]
            l = label_frame[label_frame.split.eq(split)]
            ranks = c.reference_rank.dropna()
            counts_by_split = l.draft_label_status.value_counts().to_dict()
            h = int(counts_by_split.get('HARD_NEGATIVE_REVIEW_CANDIDATE', 0))
            ordinary = int(counts_by_split.get('NEGATIVE_REVIEW_CANDIDATE', 0))
            distribution.append(dict(split=split, contexts=len(c), candidates=len(l),
                resolved_references=int(c.reference_resolved.sum()), reference_found=int(c.reference_found.sum()),
                reference_coverage_percent=percent(len(ranks), len(c)),
                reference_hit_at_3_percent=percent(int(ranks.le(3).sum()), len(c)),
                reference_hit_at_5_percent=percent(int(ranks.le(5).sum()), len(c)),
                exploratory_reference_mrr=float((1/ranks).sum()/len(c)),
                draft_label_distribution={k:int(v) for k,v in counts_by_split.items()},
                hard_negative_review_candidates=h, negative_review_candidates=ordinary,
                hard_negative_review_percent=percent(h,h+ordinary)))
        summary.update(status='EXPLORATORY_NOT_OFFICIAL', split_distribution=distribution,
                       candidate_ledger_overlap_checks=checks, cross_split_candidate_ledger_violations=0,
                       official_test_contexts=0, input_sha256=input_hashes,
                       entity_aliases_fully_verified=False, duplicate_paraphrase_audit_completed=False)
    label_frame.to_csv(prepared / 'draft_candidate_label_audit.csv', index=False, encoding='utf-8-sig')
    coverage_frame.to_csv(prepared / 'candidate_reference_coverage.csv', index=False, encoding='utf-8-sig')
    if partitioned:
        summary['output_sha256'] = {name: digest(prepared / name) for name in
                                    ('draft_candidate_label_audit.csv', 'candidate_reference_coverage.csv')}
    (reports / 'candidate_coverage_summary.json').write_text(json.dumps(summary, indent=4, allow_nan=False), encoding='utf-8')
    print(json.dumps(summary, indent=4, allow_nan=False))


def run_audit_moteml_partitioned_candidates():
    run_audit_moteml_candidates(partitioned=True)


def run_audit_baltimore_candidates():
    """Audit historical allocation proxies; never assign official accounting labels."""
    import argparse
    import csv
    import hashlib
    import json
    from collections import Counter, defaultdict
    from decimal import Decimal
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--hard-amount-ratio', default='0.01')
    args = parser.parse_args()
    ratio = Decimal(args.hard_amount_ratio)
    if not ratio.is_finite() or not 0 <= ratio <= 1:
        parser.error('Invalid amount threshold')
    base = args.data_root / 'Baltimore'
    evidence, prepared = base / 'evidence', base / 'candidate_preparation'
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    def require(condition, message):
        if not condition:
            raise ValueError(message)
    def read(path, key):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        require(rows and all(r[key] for r in rows) and len({r[key] for r in rows}) == len(rows), 'Invalid IDs: '+path.name)
        return {r[key]: r for r in rows}
    def ids(value):
        items = json.loads(value)
        require(isinstance(items, list) and items and all(isinstance(x,str) and x for x in items) and len(set(items)) == len(items), 'Invalid allocation IDs')
        return frozenset(items)
    def amount(value):
        x = Decimal(value)
        require(x.is_finite() and x > 0, 'Invalid positive amount')
        return x
    ep = evidence / 'baltimore_evidence_summary.json'
    gp = prepared / 'candidate_generation_summary.json'
    meta = json.loads(ep.read_text(encoding='utf-8-sig'))
    gen = json.loads(gp.read_text(encoding='utf-8-sig'))
    require(meta['scope']=='BALTIMORE_EXTERNAL_DEVELOPMENT_EVIDENCE_NOT_OFFICIAL_TEST' and gen['scope']=='EXTERNAL_DEVELOPMENT_ALLOCATION_PROXY_NOT_OFFICIAL_TEST', 'Unexpected scope')
    paths = {ep: digest(ep), gp: digest(gp)}
    for folder, mapping in [(base/'raw',meta['input_sha256']), (evidence,meta['output_sha256']), (evidence,gen['input_sha256']), (prepared,gen['output_sha256'])]:
        for name, expected in mapping.items():
            path = folder / name
            require(digest(path)==expected, 'Checksum mismatch: '+str(path))
            paths[path] = expected
    contexts = read(evidence/'payment_contexts.csv','context_id')
    allocations = read(evidence/'allocation_records.csv','allocation_id')
    refs = read(evidence/'historical_allocation_references.csv','context_id')
    pool = read(prepared/'draft_candidate_pool.csv','candidate_id')
    stats = read(prepared/'candidate_context_statistics.csv','context_id')
    require(set(contexts)==set(refs)==set(stats), 'Context mismatch')
    require(len(contexts)==meta['screened_contexts']==gen['total_contexts'] and len(allocations)==meta['screened_allocation_rows'] and len(pool)==gen['candidate_objects'], 'Count mismatch')
    ledger = {k:amount(v['recorded_allocated_amount']) for k,v in allocations.items()}
    require(all(v['amount_status']=='RECORDED_PAYMENT_ALLOCATION_NOT_OPEN_BALANCE' and not v['invoice_date'] and not v['open_amount'] for v in allocations.values()), 'Invalid allocation semantics')
    groups = defaultdict(list)
    for row in pool.values():
        require(row['context_id'] in contexts, 'Unknown context')
        groups[row['context_id']].append(row)
    labels, coverage = [], []
    counts, misses, types, hits = Counter(), Counter(), Counter(), Counter()
    used_refs = set()
    hit3 = hit5 = exact_amount = 0
    reciprocal = 0.0
    for cid, ctx in sorted(contexts.items()):
        target = amount(ctx['recorded_payment_amount'])
        ref = ids(refs[cid]['allocation_ids'])
        require(ref <= ledger.keys() and not ref & used_refs, 'Unknown or reused reference allocation')
        used_refs.update(ref)
        require(sum((ledger[x] for x in ref),Decimal(0))==target, 'Reference amount mismatch')
        require(refs[cid]['evidence_status']=='PUBLISHED_ALLOCATION_GROUP' and not refs[cid]['official_label'] and not refs[cid]['reviewer_id'], 'Unexpected official reference')
        kind = 'ONE_TO_ONE' if len(ref)==1 else 'ONE_TO_MANY'
        types[kind] += 1
        rows = sorted(groups[cid],key=lambda r:int(r['heuristic_rank']))
        require(len(rows)==int(stats[cid]['total_candidates']), 'Statistics mismatch')
        require([int(r['heuristic_rank']) for r in rows]==list(range(1,len(rows)+1)), 'Rank mismatch')
        seen, checked = set(), []
        for row in rows:
            members = ids(row['ledger_ids'])
            require(members <= ledger.keys() and members not in seen, 'Unknown or duplicate candidate group')
            seen.add(members)
            total = sum((ledger[x] for x in members),Decimal(0))
            gap = abs(target-total)
            payload = json.dumps(['Baltimore',cid,sorted(members)],separators=(',',':'))
            require(row['candidate_id']==hashlib.sha256(payload.encode()).hexdigest(), 'Candidate ID mismatch')
            require(int(row['ledger_count'])==len(members) and row['candidate_type']==('ONE_TO_ONE' if len(members)==1 else 'ONE_TO_MANY'), 'Candidate type mismatch')
            require(Decimal(row['bank_amount'])==target and Decimal(row['ledger_total'])==total and Decimal(row['amount_difference'])==gap and Decimal(row['relative_amount_difference'])==gap/target, 'Candidate amount mismatch')
            require(row['source']=='Baltimore' and row['split']=='external_development_evidence' and row['candidate_status']=='ALLOCATION_PROXY_NOT_OFFICIAL' and row['currency_match']=='UNKNOWN' and row['cutoff_status']=='UNVERIFIED' and row['open_balance_status']=='UNVERIFIED' and not row['date_difference_days'] and not row['currency'] and not row['vendor_similarity'], 'Unexpected candidate semantics')
            exact_amount += int(gap==0)
            checked.append((row,members,gap))
        rank = next((int(r['heuristic_rank']) for r,m,g in checked if m==ref),None)
        reason = ''
        if rank is not None:
            hits[kind] += 1
            hit3 += int(rank<=3)
            hit5 += int(rank<=5)
            reciprocal += 1/rank
        else:
            reason = 'EMPTY_POOL' if not rows else ('GROUP_SIZE_LIMIT' if len(ref)>1 and len(ref) not in gen['configuration']['group_sizes'] else 'POOL_LIMIT_OR_SEARCH_RESTRICTION')
            misses[reason] += 1
        for row,members,gap in checked:
            hard = False
            draft = ''
            if members==ref:
                status,draft = 'HISTORICAL_POSITIVE_CANDIDATE',1
            elif rank is None:
                status = 'UNKNOWN_REFERENCE_NOT_IN_POOL'
            elif members & ref:
                status = 'UNKNOWN_PARTIAL_REFERENCE'
            else:
                hard = gap/target <= ratio
                status = 'HARD_NEGATIVE_REVIEW_CANDIDATE' if hard else 'NEGATIVE_REVIEW_CANDIDATE'
            counts[status] += 1
            labels.append(dict(source='Baltimore',context_id=cid,candidate_id=row['candidate_id'],candidate_type=row['candidate_type'],draft_reference_label=draft,draft_label_status=status,historical_reference_overlap=len(members&ref),hard_negative_candidate=hard,review_status='PENDING',relevance_label='',is_hard_negative=''))
        coverage.append(dict(source='Baltimore',context_id=cid,reference_type=kind,reference_ledger_count=len(ref),candidate_count=len(rows),reference_found=rank is not None,reference_rank=rank if rank is not None else '',miss_reasons=reason,review_status='PENDING'))
    require(used_refs==set(ledger) and len(labels)==len(pool) and exact_amount==gen['exact_amount_candidates'], 'Audit total mismatch')
    require(all(digest(p)==h for p,h in paths.items()), 'Input changed during audit')
    outputs = [('draft_candidate_label_audit.csv',labels),('candidate_reference_coverage.csv',coverage)]
    for name,rows in outputs:
        with (prepared/name).open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    def percent(a,b):
        return round(100*a/b,4) if b else None
    n=len(contexts)
    found=sum(hits.values())
    hard=counts['HARD_NEGATIVE_REVIEW_CANDIDATE']
    neg=counts['NEGATIVE_REVIEW_CANDIDATE']
    summary=dict(source='Baltimore',scope='EXTERNAL_DEVELOPMENT_ALLOCATION_REFERENCE_AUDIT_NOT_OFFICIAL_TEST',total_contexts=n,total_candidates=len(pool),reference_found_contexts=found,reference_missing_contexts=n-found,reference_coverage_percent=percent(found,n),reference_hit_at_3_percent=percent(hit3,n),reference_hit_at_5_percent=percent(hit5,n),exploratory_reference_mrr=reciprocal/n,coverage_by_reference_type={k:dict(total=v,found=hits[k],coverage_percent=percent(hits[k],v)) for k,v in types.items()},draft_label_distribution=dict(counts),reference_miss_reasons=dict(misses),hard_negative_review_candidates=hard,negative_review_candidates=neg,hard_negative_review_percent=percent(hard,hard+neg),hard_negative_rule=dict(relative_amount_threshold=str(ratio),amount_only=True),verified_labels=0,official_test_contexts=0,open_balance_verified=False,official_cutoff_verified=False,cross_source_leakage_verified=False,g0='PENDING',g1='NOT_COMPLETED',input_sha256={str(p.relative_to(base)):h for p,h in paths.items()},output_sha256={name:digest(prepared/name) for name,_ in outputs})
    (prepared/'candidate_coverage_summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2,allow_nan=False))


WORKFLOWS = {
    'audit_baltimore_candidates': run_audit_baltimore_candidates,
    'audit_moteml_partitioned_candidates': run_audit_moteml_partitioned_candidates,
    'audit_moteml_candidates': run_audit_moteml_candidates,
    'audit_candidate_coverage': run_audit_candidate_coverage,
    'diagnose_group_candidate_misses': run_diagnose_group_candidate_misses,
    'audit_candidate_coverage_v2': run_audit_candidate_coverage_v2,
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("Usage: python " + sys.argv[0] + " WORKFLOW [OPTIONS]")
        print("Workflows:")
        for name in WORKFLOWS:
            print("  " + name)
        return
    workflow = sys.argv.pop(1)
    if workflow not in WORKFLOWS:
        raise SystemExit("Unknown workflow: " + workflow)
    WORKFLOWS[workflow]()


if __name__ == "__main__":
    main()
