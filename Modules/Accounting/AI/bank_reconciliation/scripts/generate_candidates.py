"""Grouped week-one workflows. Select a workflow before its original CLI options."""
import sys

def run_generate_benchrec_candidates():
    import argparse
    import hashlib
    import json
    from collections import Counter
    from decimal import Decimal, InvalidOperation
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


    def parse_amount(value):
        try:
            amount = Decimal(str(value))
            return amount if amount.is_finite() else None

        except (InvalidOperation, ValueError):
            return None


    def make_candidate_id(context_id, ledger_ids):

        payload = json.dumps(
            ["BenchRec", context_id, sorted(ledger_ids)],
            ensure_ascii=False,
            separators=(",", ":")
        )

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()


    def prepare_ledger(frame):

        frame = frame.copy()

        frame["parsed_amount"] = frame[
            "amount"
        ].map(parse_amount)

        frame["parsed_value_date"] = pd.to_datetime(
            frame["value_date"],
            errors="coerce",
            utc=True,
            format="mixed"
        )

        frame["parsed_import_date"] = pd.to_datetime(
            frame["import_date"],
            errors="coerce",
            utc=True,
            format="mixed"
        )

        frame["currency"] = (
            frame["currency"]
            .str.strip()
            .str.upper()
        )

        valid = (
            frame["parsed_amount"].notna()
            & frame["parsed_value_date"].notna()
            & frame["parsed_import_date"].notna()
            & frame["currency"].ne("")
        )

        return frame.loc[valid].copy()


    def create_candidate(
        context_id,
        bank_amount,
        bank_date,
        currency,
        ledger_rows
    ):

        ledger_ids = sorted([
            item.transaction_id
            for item in ledger_rows
        ])

        total = sum(
            (
                item.parsed_amount
                for item in ledger_rows
            ),
            Decimal("0")
        )

        difference = abs(bank_amount - total)

        date_difference = max(
            (
                bank_date - item.parsed_value_date
            ).total_seconds() / 86400
            for item in ledger_rows
        )

        relative_difference = (
            difference / abs(bank_amount)
            if bank_amount != 0
            else None
        )

        return {
            "source": "BenchRec",
            "context_id": context_id,
            "candidate_id": make_candidate_id(
                context_id,
                ledger_ids
            ),
            "candidate_type": (
                "ONE_TO_ONE"
                if len(ledger_ids) == 1
                else "ONE_TO_MANY"
            ),
            "ledger_ids": json.dumps(ledger_ids),
            "ledger_count": len(ledger_ids),
            "currency": currency,
            "currency_match": True,
            "bank_amount": str(bank_amount),
            "ledger_total": str(total),
            "amount_difference": str(difference),
            "relative_amount_difference": (
                str(relative_difference)
                if relative_difference is not None
                else ""
            ),
            "date_difference_days": round(
                date_difference, 6
            ),
            "cutoff_status": "PROVISIONAL",
            "open_balance_status": "UNVERIFIED",
            "candidate_status": "DRAFT_PENDING_G0"
        }


    def candidate_sort_key(item):

        return (
            Decimal(item["amount_difference"]),
            item["date_difference_days"],
            item["ledger_count"],
            item["candidate_id"]
        )


    def main():

        parser = argparse.ArgumentParser()

        parser.add_argument(
            "--data-root",
            required=True
        )

        parser.add_argument(
            "--window-days",
            type=int,
            default=30
        )

        parser.add_argument(
            "--max-single",
            type=int,
            default=20
        )

        parser.add_argument(
            "--group-pool-size",
            type=int,
            default=20
        )

        parser.add_argument(
            "--max-group",
            type=int,
            default=10
        )

        args = parser.parse_args()

        if min(
            args.window_days,
            args.max_single,
            args.group_pool_size,
            args.max_group
        ) <= 0:
            raise ValueError(
                "All candidate parameters must be positive."
            )

        if args.group_pool_size > 30:
            raise ValueError(
                "Group pool size must not exceed 30."
            )

        base = Path(args.data_root) / "BenchRec"

        transformed = base / "transformed"
        prepared = base / "candidate_preparation"
        reports = base / "reports"

        reports.mkdir(
            parents=True,
            exist_ok=True
        )

        contexts = read_csv(
            prepared / "draft_contexts.csv"
        )

        ledger_raw = read_csv(
            transformed / "benchrec_train_side_a.csv"
        )

        if contexts["context_id"].duplicated().any():
            raise ValueError("Duplicate context IDs.")

        if ledger_raw["transaction_id"].duplicated().any():
            raise ValueError("Duplicate ledger IDs.")

        # No historical reference file is loaded.
        # Candidate generation uses only context
        # and transaction information.

        ledger = prepare_ledger(ledger_raw)

        ledger_by_currency = {
            currency: group.copy()
            for currency, group
            in ledger.groupby("currency")
        }

        results = []
        context_statistics = []

        print("=" * 65)
        print("BENCHREC CANDIDATE GENERATION")
        print("=" * 65)

        print("\n1. INPUT OVERVIEW")
        print("Contexts:", len(contexts))
        print("Ledger rows:", len(ledger_raw))
        print("Valid ledger rows:", len(ledger))

        print("\n2. GENERATION CONFIGURATION")
        print("Date window:", args.window_days)
        print("Max single:", args.max_single)
        print("Group pool size:", args.group_pool_size)
        print("Max group:", args.max_group)
        print("Group sizes: 2 and 3")

        print("\n3. GENERATING CANDIDATES")

        for index, context in enumerate(
            contexts.itertuples(index=False),
            start=1
        ):

            context_id = context.context_id

            bank_amount = parse_amount(
                context.bank_amount
            )

            bank_date = pd.to_datetime(
                context.transaction_date,
                errors="coerce",
                utc=True
            )

            cutoff = pd.to_datetime(
                context.provisional_cutoff,
                errors="coerce",
                utc=True
            )

            currency = (
                context.bank_currency
                .strip()
                .upper()
            )

            if (
                bank_amount is None
                or pd.isna(bank_date)
                or pd.isna(cutoff)
                or not currency
            ):

                context_statistics.append({
                    "context_id": context_id,
                    "eligible_ledger_count": 0,
                    "single_candidates": 0,
                    "group_candidates": 0,
                    "total_candidates": 0,
                    "status": "INVALID_CONTEXT"
                })

                continue

            currency_ledger = ledger_by_currency.get(
                currency
            )

            if currency_ledger is None:

                context_statistics.append({
                    "context_id": context_id,
                    "eligible_ledger_count": 0,
                    "single_candidates": 0,
                    "group_candidates": 0,
                    "total_candidates": 0,
                    "status": "EMPTY_POOL"
                })

                continue

            earliest_date = (
                bank_date
                - pd.Timedelta(days=args.window_days)
            )

            eligible = currency_ledger.loc[
                (
                    currency_ledger["parsed_import_date"]
                    <= cutoff
                )
                & (
                    currency_ledger["parsed_value_date"]
                    <= bank_date
                )
                & (
                    currency_ledger["parsed_value_date"]
                    >= earliest_date
                )
            ].copy()

            if eligible.empty:

                context_statistics.append({
                    "context_id": context_id,
                    "eligible_ledger_count": 0,
                    "single_candidates": 0,
                    "group_candidates": 0,
                    "total_candidates": 0,
                    "status": "EMPTY_POOL"
                })

                continue

            eligible["amount_gap"] = eligible[
                "parsed_amount"
            ].map(
                lambda value: abs(bank_amount - value)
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

            # One-to-one candidates.

            single_rows = list(
                eligible.head(
                    args.max_single
                ).itertuples(index=False)
            )

            singles = [
                create_candidate(
                    context_id,
                    bank_amount,
                    bank_date,
                    currency,
                    [item]
                )
                for item in single_rows
            ]

            # One-to-many candidates.
            # Use a bounded search to avoid
            # combinatorial explosion.

            group_pool = eligible.loc[
                eligible["parsed_amount"].map(
                    lambda value: (
                        value != 0
                        and bank_amount != 0
                        and value * bank_amount > 0
                        and abs(value) <= abs(bank_amount)
                    )
                )
            ].head(args.group_pool_size)

            group_rows = list(
                group_pool.itertuples(index=False)
            )

            group_options = []

            for size in [2, 3]:

                for members in combinations(
                    group_rows,
                    size
                ):

                    total = sum(
                        (
                            item.parsed_amount
                            for item in members
                        ),
                        Decimal("0")
                    )

                    difference = abs(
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

                    group_options.append((
                        difference,
                        date_gap,
                        member_ids,
                        members
                    ))

            group_options.sort(
                key=lambda item: (
                    item[0],
                    item[1],
                    item[2]
                )
            )

            groups = [
                create_candidate(
                    context_id,
                    bank_amount,
                    bank_date,
                    currency,
                    option[3]
                )
                for option in group_options[
                    :args.max_group
                ]
            ]

            candidates = singles + groups

            candidates.sort(
                key=candidate_sort_key
            )

            for rank, candidate in enumerate(
                candidates,
                start=1
            ):

                candidate["heuristic_rank"] = rank

            results.extend(candidates)

            context_statistics.append({
                "context_id": context_id,
                "eligible_ledger_count": len(eligible),
                "single_candidates": len(singles),
                "group_candidates": len(groups),
                "total_candidates": len(candidates),
                "status": (
                    "POOL_CREATED"
                    if candidates
                    else "EMPTY_POOL"
                )
            })

            if index % 100 == 0:
                print(
                    f"Processed {index}/{len(contexts)}"
                )

        if not results:
            raise ValueError(
                "No candidate objects generated."
            )

        candidates = pd.DataFrame(results)

        stats = pd.DataFrame(
            context_statistics
        )

        if candidates["candidate_id"].duplicated().any():
            raise ValueError(
                "Duplicate candidate IDs."
            )

        if len(stats) != len(contexts):
            raise ValueError(
                "Context statistics row mismatch."
            )

        if not set(
            candidates["context_id"]
        ).issubset(set(contexts["context_id"])):
            raise ValueError(
                "Unknown context in candidate pool."
            )

        forbidden_columns = {
            "matchId",
            "source_group_id",
            "targetAllocation",
            "A_allocation",
            "reference_ledger_ids",
            "relevance_label"
        }

        if forbidden_columns & set(candidates.columns):
            raise ValueError(
                "Historical columns in candidate pool."
            )

        type_counts = Counter(
            candidates["candidate_type"]
        )

        exact_amount_count = sum(
            Decimal(value) == 0
            for value in candidates["amount_difference"]
        )

        summary = {
            "source": "BenchRec",
            "status": "DRAFT_PENDING_G0",
            "configuration": {
                "window_days": args.window_days,
                "max_single": args.max_single,
                "group_pool_size": args.group_pool_size,
                "max_group": args.max_group,
                "group_sizes": [2, 3]
            },
            "total_contexts": len(contexts),
            "contexts_with_candidates": int(
                stats["total_candidates"].gt(0).sum()
            ),
            "empty_contexts": int(
                stats["total_candidates"].eq(0).sum()
            ),
            "candidate_objects": len(candidates),
            "one_to_one_candidates": int(
                type_counts["ONE_TO_ONE"]
            ),
            "one_to_many_candidates": int(
                type_counts["ONE_TO_MANY"]
            ),
            "exact_amount_candidates": int(
                exact_amount_count
            ),
            "minimum_candidates_per_context": int(
                stats["total_candidates"].min()
            ),
            "maximum_candidates_per_context": int(
                stats["total_candidates"].max()
            ),
            "mean_candidates_per_context": float(
                stats["total_candidates"].mean()
            ),
            "historical_reference_file_loaded": False,
            "verified_labels_generated": 0,
            "open_balance_verified": False,
            "official_cutoff_verified": False,
            "candidate_recall_measured": False,
            "official_training_split": False
        }

        candidates_path = (
            prepared / "draft_candidate_pool.csv"
        )

        stats_path = (
            prepared / "candidate_context_statistics.csv"
        )

        report_path = (
            reports / "candidate_generation_summary.json"
        )

        candidates.to_csv(
            candidates_path,
            index=False,
            encoding="utf-8-sig"
        )

        stats.to_csv(
            stats_path,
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

        print("\n4. CANDIDATE RESULTS")

        for key in [
            "total_contexts",
            "contexts_with_candidates",
            "empty_contexts",
            "candidate_objects",
            "one_to_one_candidates",
            "one_to_many_candidates",
            "exact_amount_candidates",
            "minimum_candidates_per_context",
            "maximum_candidates_per_context",
            "mean_candidates_per_context"
        ]:

            print(f"{key}: {summary[key]}")

        print("\n5. OUTPUT FILES")
        print(candidates_path)
        print(stats_path)
        print(report_path)

        print("\n" + "=" * 65)
        print("CANDIDATE GENERATION COMPLETED")
        print("Historical reference file loaded: False")
        print("Duplicate candidate IDs: 0")
        print("Verified labels generated: 0")
        print("No raw data modified.")
        print("No model training performed.")
        print("Status: DRAFT_PENDING_G0")
        print("=" * 65)


    main()


def run_generate_benchrec_candidates_v2():
    import argparse
    import hashlib
    import json
    from collections import Counter
    from decimal import Decimal, InvalidOperation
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


    def parse_amount(value):
        try:
            amount = Decimal(str(value))
            return amount if amount.is_finite() else None

        except (InvalidOperation, ValueError):
            return None


    def make_candidate_id(context_id, ledger_ids):

        payload = json.dumps(
            ["BenchRec", context_id, sorted(ledger_ids)],
            ensure_ascii=False,
            separators=(",", ":")
        )

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()


    def prepare_ledger(frame):

        frame = frame.copy()

        frame["parsed_amount"] = frame[
            "amount"
        ].map(parse_amount)

        frame["parsed_value_date"] = pd.to_datetime(
            frame["value_date"],
            errors="coerce",
            utc=True,
            format="mixed"
        )

        frame["parsed_import_date"] = pd.to_datetime(
            frame["import_date"],
            errors="coerce",
            utc=True,
            format="mixed"
        )

        frame["currency"] = (
            frame["currency"]
            .str.strip()
            .str.upper()
        )

        valid = (
            frame["parsed_amount"].notna()
            & frame["parsed_value_date"].notna()
            & frame["parsed_import_date"].notna()
            & frame["currency"].ne("")
        )

        return frame.loc[valid].copy()


    def create_candidate(
        context_id,
        bank_amount,
        bank_date,
        currency,
        ledger_rows
    ):

        ledger_ids = sorted([
            item.transaction_id
            for item in ledger_rows
        ])

        total = sum(
            (
                item.parsed_amount
                for item in ledger_rows
            ),
            Decimal("0")
        )

        difference = abs(bank_amount - total)

        date_difference = max(
            (
                bank_date - item.parsed_value_date
            ).total_seconds() / 86400
            for item in ledger_rows
        )

        relative_difference = (
            difference / abs(bank_amount)
            if bank_amount != 0
            else None
        )

        return {
            "source": "BenchRec",
            "context_id": context_id,
            "candidate_id": make_candidate_id(
                context_id,
                ledger_ids
            ),
            "candidate_type": (
                "ONE_TO_ONE"
                if len(ledger_ids) == 1
                else "ONE_TO_MANY"
            ),
            "ledger_ids": json.dumps(ledger_ids),
            "ledger_count": len(ledger_ids),
            "currency": currency,
            "currency_match": True,
            "bank_amount": str(bank_amount),
            "ledger_total": str(total),
            "amount_difference": str(difference),
            "relative_amount_difference": (
                str(relative_difference)
                if relative_difference is not None
                else ""
            ),
            "date_difference_days": round(
                date_difference, 6
            ),
            "cutoff_status": "PROVISIONAL",
            "open_balance_status": "UNVERIFIED",
            "candidate_status": "DRAFT_PENDING_G0"
        }


    def candidate_sort_key(item):

        return (
            Decimal(item["amount_difference"]),
            item["date_difference_days"],
            item["ledger_count"],
            item["candidate_id"]
        )


    def main():

        parser = argparse.ArgumentParser()

        parser.add_argument(
            "--data-root",
            required=True
        )

        parser.add_argument(
            "--window-days",
            type=int,
            default=30
        )

        parser.add_argument(
            "--max-single",
            type=int,
            default=20
        )

        parser.add_argument(
            "--group-pool-size",
            type=int,
            default=20
        )

        parser.add_argument(
            "--max-group",
            type=int,
            default=10
        )

        args = parser.parse_args()

        if min(
            args.window_days,
            args.max_single,
            args.group_pool_size,
            args.max_group
        ) <= 0:
            raise ValueError(
                "All candidate parameters must be positive."
            )

        if args.group_pool_size > 30:
            raise ValueError(
                "Group pool size must not exceed 30."
            )

        base = Path(args.data_root) / "BenchRec"

        transformed = base / "transformed"
        prepared = base / "candidate_preparation"
        reports = base / "reports"

        reports.mkdir(
            parents=True,
            exist_ok=True
        )

        contexts = read_csv(
            prepared / "draft_contexts.csv"
        )

        ledger_raw = read_csv(
            transformed / "benchrec_train_side_a.csv"
        )

        if contexts["context_id"].duplicated().any():
            raise ValueError("Duplicate context IDs.")

        if ledger_raw["transaction_id"].duplicated().any():
            raise ValueError("Duplicate ledger IDs.")

        # No historical reference file is loaded.
        # Candidate generation uses only context
        # and transaction information.

        ledger = prepare_ledger(ledger_raw)

        ledger_by_currency = {
            currency: group.copy()
            for currency, group
            in ledger.groupby("currency")
        }

        results = []
        context_statistics = []

        print("=" * 65)
        print("BENCHREC CANDIDATE GENERATION V2")
        print("=" * 65)

        print("\n1. INPUT OVERVIEW")
        print("Contexts:", len(contexts))
        print("Ledger rows:", len(ledger_raw))
        print("Valid ledger rows:", len(ledger))

        print("\n2. GENERATION CONFIGURATION")
        print("Date window:", args.window_days)
        print("Max single:", args.max_single)
        print("Group pool size:", args.group_pool_size)
        print("Max group:", args.max_group)
        print("Group sizes: 2 and 3")

        print("\n3. GENERATING CANDIDATES")

        for index, context in enumerate(
            contexts.itertuples(index=False),
            start=1
        ):

            context_id = context.context_id

            bank_amount = parse_amount(
                context.bank_amount
            )

            bank_date = pd.to_datetime(
                context.transaction_date,
                errors="coerce",
                utc=True
            )

            cutoff = pd.to_datetime(
                context.provisional_cutoff,
                errors="coerce",
                utc=True
            )

            currency = (
                context.bank_currency
                .strip()
                .upper()
            )

            if (
                bank_amount is None
                or pd.isna(bank_date)
                or pd.isna(cutoff)
                or not currency
            ):

                context_statistics.append({
                    "context_id": context_id,
                    "eligible_ledger_count": 0,
                    "single_candidates": 0,
                    "group_candidates": 0,
                    "total_candidates": 0,
                    "status": "INVALID_CONTEXT"
                })

                continue

            currency_ledger = ledger_by_currency.get(
                currency
            )

            if currency_ledger is None:

                context_statistics.append({
                    "context_id": context_id,
                    "eligible_ledger_count": 0,
                    "single_candidates": 0,
                    "group_candidates": 0,
                    "total_candidates": 0,
                    "status": "EMPTY_POOL"
                })

                continue

            earliest_date = (
                bank_date
                - pd.Timedelta(days=args.window_days)
            )

            eligible = currency_ledger.loc[
                (
                    currency_ledger["parsed_import_date"]
                    <= cutoff
                )
                & (
                    currency_ledger["parsed_value_date"]
                    <= bank_date
                )
                & (
                    currency_ledger["parsed_value_date"]
                    >= earliest_date
                )
            ].copy()

            if eligible.empty:

                context_statistics.append({
                    "context_id": context_id,
                    "eligible_ledger_count": 0,
                    "single_candidates": 0,
                    "group_candidates": 0,
                    "total_candidates": 0,
                    "status": "EMPTY_POOL"
                })

                continue

            eligible["amount_gap"] = eligible[
                "parsed_amount"
            ].map(
                lambda value: abs(bank_amount - value)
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

            # One-to-one candidates.

            single_rows = list(
                eligible.head(
                    args.max_single
                ).itertuples(index=False)
            )

            singles = [
                create_candidate(
                    context_id,
                    bank_amount,
                    bank_date,
                    currency,
                    [item]
                )
                for item in single_rows
            ]

            # One-to-many candidates.
            # Use a bounded search to avoid
            # combinatorial explosion.

            group_pool = eligible.loc[
                eligible["parsed_amount"].map(
                    lambda value: (
                        value != 0 and bank_amount != 0
                    )
                )
            ].head(args.group_pool_size)

            group_rows = list(
                group_pool.itertuples(index=False)
            )

            group_options = []

            for size in [2, 3]:

                for members in combinations(
                    group_rows,
                    size
                ):

                    total = sum(
                        (
                            item.parsed_amount
                            for item in members
                        ),
                        Decimal("0")
                    )

                    difference = abs(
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

                    group_options.append((
                        difference,
                        date_gap,
                        member_ids,
                        members
                    ))

            group_options.sort(
                key=lambda item: (
                    item[0],
                    item[1],
                    item[2]
                )
            )

            groups = [
                create_candidate(
                    context_id,
                    bank_amount,
                    bank_date,
                    currency,
                    option[3]
                )
                for option in group_options[
                    :args.max_group
                ]
            ]

            candidates = singles + groups

            candidates.sort(
                key=candidate_sort_key
            )

            for rank, candidate in enumerate(
                candidates,
                start=1
            ):

                candidate["heuristic_rank"] = rank

            results.extend(candidates)

            context_statistics.append({
                "context_id": context_id,
                "eligible_ledger_count": len(eligible),
                "single_candidates": len(singles),
                "group_candidates": len(groups),
                "total_candidates": len(candidates),
                "status": (
                    "POOL_CREATED"
                    if candidates
                    else "EMPTY_POOL"
                )
            })

            if index % 100 == 0:
                print(
                    f"Processed {index}/{len(contexts)}"
                )

        if not results:
            raise ValueError(
                "No candidate objects generated."
            )

        candidates = pd.DataFrame(results)

        stats = pd.DataFrame(
            context_statistics
        )

        if candidates["candidate_id"].duplicated().any():
            raise ValueError(
                "Duplicate candidate IDs."
            )

        if len(stats) != len(contexts):
            raise ValueError(
                "Context statistics row mismatch."
            )

        if not set(
            candidates["context_id"]
        ).issubset(set(contexts["context_id"])):
            raise ValueError(
                "Unknown context in candidate pool."
            )

        forbidden_columns = {
            "matchId",
            "source_group_id",
            "targetAllocation",
            "A_allocation",
            "reference_ledger_ids",
            "relevance_label"
        }

        if forbidden_columns & set(candidates.columns):
            raise ValueError(
                "Historical columns in candidate pool."
            )

        type_counts = Counter(
            candidates["candidate_type"]
        )

        exact_amount_count = sum(
            Decimal(value) == 0
            for value in candidates["amount_difference"]
        )

        summary = {
            "source": "BenchRec",
            "status": "DRAFT_PENDING_G0",
            "configuration": {
                "window_days": args.window_days,
                "max_single": args.max_single,
                "group_pool_size": args.group_pool_size,
                "max_group": args.max_group,
                "group_sizes": [2, 3], "allow_mixed_sign": True, "allow_oversized_members": True
            },
            "total_contexts": len(contexts),
            "contexts_with_candidates": int(
                stats["total_candidates"].gt(0).sum()
            ),
            "empty_contexts": int(
                stats["total_candidates"].eq(0).sum()
            ),
            "candidate_objects": len(candidates),
            "one_to_one_candidates": int(
                type_counts["ONE_TO_ONE"]
            ),
            "one_to_many_candidates": int(
                type_counts["ONE_TO_MANY"]
            ),
            "exact_amount_candidates": int(
                exact_amount_count
            ),
            "minimum_candidates_per_context": int(
                stats["total_candidates"].min()
            ),
            "maximum_candidates_per_context": int(
                stats["total_candidates"].max()
            ),
            "mean_candidates_per_context": float(
                stats["total_candidates"].mean()
            ),
            "historical_reference_file_loaded": False,
            "verified_labels_generated": 0,
            "open_balance_verified": False,
            "official_cutoff_verified": False,
            "candidate_recall_measured": False,
            "official_training_split": False
        }

        candidates_path = (
            prepared / "draft_candidate_pool_v2.csv"
        )

        stats_path = (
            prepared / "candidate_context_statistics_v2.csv"
        )

        report_path = (
            reports / "candidate_generation_v2_summary.json"
        )

        candidates.to_csv(
            candidates_path,
            index=False,
            encoding="utf-8-sig"
        )

        stats.to_csv(
            stats_path,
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

        print("\n4. CANDIDATE RESULTS")

        for key in [
            "total_contexts",
            "contexts_with_candidates",
            "empty_contexts",
            "candidate_objects",
            "one_to_one_candidates",
            "one_to_many_candidates",
            "exact_amount_candidates",
            "minimum_candidates_per_context",
            "maximum_candidates_per_context",
            "mean_candidates_per_context"
        ]:

            print(f"{key}: {summary[key]}")

        print("\n5. OUTPUT FILES")
        print(candidates_path)
        print(stats_path)
        print(report_path)

        print("\n" + "=" * 65)
        print("CANDIDATE GENERATION COMPLETED")
        print("Historical reference file loaded: False")
        print("Duplicate candidate IDs: 0")
        print("Verified labels generated: 0")
        print("No raw data modified.")
        print("No model training performed.")
        print("Status: DRAFT_PENDING_G0")
        print("=" * 65)


    main()


def run_generate_moteml_candidates(partitioned=False):
    """Generate exploratory candidates from bank inputs and recorded invoices only."""
    import argparse
    import hashlib
    import json
    import re
    from collections import defaultdict
    from decimal import Decimal, InvalidOperation
    from difflib import SequenceMatcher
    from itertools import combinations
    from pathlib import Path

    import pandas as pd

    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--window-days', type=int, default=90)
    parser.add_argument('--max-single', type=int, default=20)
    parser.add_argument('--group-pool-size', type=int, default=12)
    parser.add_argument('--max-group', type=int, default=10)
    args = parser.parse_args()
    if min(args.window_days, args.max_single, args.group_pool_size, args.max_group) <= 0 or args.group_pool_size > 16:
        parser.error('Parameters must be positive; group pool size must not exceed 16.')
    base = args.data_root.resolve() / 'MoteML'
    prepared = base / 'candidate_preparation'
    reports = base / 'reports'
    contexts = pd.read_csv(prepared / 'draft_contexts.csv', dtype=str, keep_default_na=False)
    ledger = pd.read_csv(base / 'transformed' / 'ledger_invoices.csv', dtype=str, keep_default_na=False)
    for frame, key, required in [
        (contexts, 'context_id', ['source', 'region', 'context_id', 'bank_amount', 'transaction_date', 'provisional_cutoff', 'description', 'bank_currency']),
        (ledger, 'ledger_id', ['source', 'region', 'ledger_id', 'invoice_date', 'recorded_amount', 'vendor', 'currency'])
    ]:
        if set(required) - set(frame.columns):
            raise ValueError(f'Missing columns: {set(required) - set(frame.columns)}')
        if frame[key].str.strip().eq('').any() or frame[key].duplicated().any():
            raise ValueError(f'Missing or duplicate {key}')
        if not frame.source.eq('MoteML').all() or not frame.region.isin(['baton-rouge', 'urbana']).all():
            raise ValueError('Unexpected source or region')

    split_names = ['draft_train', 'draft_validation', 'draft_test']
    context_split, ledger_split = {}, {}
    input_hashes = {}
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    if partitioned:
        partition = base / 'splits' / 'week2_source_partition'
        metadata_path = partition / 'split_metadata.json'
        metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
        if not metadata['source_partition_feasible'] or metadata['total_detected_overlap'] != 0:
            raise ValueError('Source partition is not feasible')
        ledger_path = base / 'transformed' / 'ledger_invoices.csv'
        if digest(ledger_path) != metadata['input_sha256']['ledger']:
            raise ValueError('Ledger changed since source partition')
        bank_path = base / 'transformed' / 'bank_transactions.csv'
        if digest(bank_path) != metadata['input_sha256']['bank']:
            raise ValueError('Bank source changed since partition')
        bank_source = pd.read_csv(bank_path, dtype=str, keep_default_na=False)
        if set(bank_source.context_id) != set(contexts.context_id) or bank_source.context_id.duplicated().any():
            raise ValueError('Bank/context ID mismatch')
        for field, source_field in [('region', 'region'), ('bank_amount', 'amount'), ('transaction_date', 'transaction_date'), ('description', 'description'), ('bank_currency', 'currency')]:
            left = contexts.set_index('context_id')[field].sort_index()
            right = bank_source.set_index('context_id')[source_field].sort_index()
            if field == 'bank_amount':
                # Context preparation may normalize decimal formatting.
                if any(Decimal(x) != Decimal(y) for x, y in zip(left, right)):
                    raise ValueError('Bank amount mismatch')
            elif not left.equals(right):
                raise ValueError(f'Bank/context mismatch: {field}')
        for name, frame, key, mapping in [
            ('context_assignments', contexts, 'context_id', context_split),
            ('ledger_assignments', ledger, 'ledger_id', ledger_split),
        ]:
            path = partition / f'{name}.csv'
            if digest(path) != metadata['output_sha256'][name]:
                raise ValueError(f'Partition checksum mismatch: {name}')
            assignments = pd.read_csv(path, dtype=str, keep_default_na=False)
            if assignments[key].duplicated().any() or set(assignments[key]) != set(frame[key]):
                raise ValueError(f'Partition ID mismatch: {name}')
            if not assignments.split.isin(split_names).all():
                raise ValueError(f'Invalid split: {name}')
            if not assignments.set_index(key).region.sort_index().equals(frame.set_index(key).region.sort_index()):
                raise ValueError(f'Partition region mismatch: {name}')
            mapping.update(zip(assignments[key], assignments.split))
            input_hashes[name] = digest(path)
        input_hashes.update({'partition_metadata': digest(metadata_path), 'contexts': digest(prepared / 'draft_contexts.csv'), 'ledger': digest(ledger_path), 'bank': digest(bank_path)})

    def amount(value):
        try:
            result = Decimal(value)
            return result if result.is_finite() else None
        except InvalidOperation:
            return None

    def normalize(value):
        return re.sub(r'\s*&\s*', '&', ' '.join(value.upper().split()))

    by_region = defaultdict(list)
    invalid_ledger = 0
    for row in ledger.itertuples(index=False):
        value = amount(row.recorded_amount)
        date = pd.to_datetime(row.invoice_date, format='%Y-%m-%d', errors='coerce')
        if value is None or value <= 0 or pd.isna(date):
            invalid_ledger += 1
            continue
        by_region[(row.region, ledger_split.get(row.ledger_id))].append((row.ledger_id, value, date, normalize(row.vendor), row.currency.strip().upper()))

    results, stats = [], []
    columns = ['source', 'region', 'context_id', 'candidate_id', 'candidate_type', 'ledger_ids', 'ledger_count', 'currency', 'currency_match', 'bank_amount', 'ledger_total', 'amount_difference', 'relative_amount_difference', 'date_difference_days', 'vendor_similarity', 'cutoff_status', 'open_balance_status', 'candidate_status', 'heuristic_rank']
    for index, ctx in enumerate(contexts.itertuples(index=False), 1):
        bank = amount(ctx.bank_amount)
        date = pd.to_datetime(ctx.transaction_date, format='%Y-%m-%d', errors='coerce')
        cutoff = pd.to_datetime(ctx.provisional_cutoff, format='%Y-%m-%d', errors='coerce')
        if bank is None or bank >= 0 or pd.isna(date) or pd.isna(cutoff) or cutoff != date:
            raise ValueError(f'Invalid context: {ctx.context_id}')
        target = -bank
        currency = ctx.bank_currency.strip().upper()
        name = normalize(ctx.description)
        earliest = date - pd.Timedelta(days=args.window_days)
        similarities = {}
        eligible = []
        for lid, value, issued, vendor, cur in by_region[(ctx.region, context_split.get(ctx.context_id))]:
            if not earliest <= issued <= cutoff or (currency and cur and currency != cur):
                continue
            if vendor not in similarities:
                similarities[vendor] = SequenceMatcher(None, name, vendor, autojunk=False).ratio() if name and vendor else 0.0
            eligible.append((lid, value, (date-issued).days, vendor, cur, similarities[vendor]))

        def option(members):
            ids = tuple(sorted(m[0] for m in members))
            total = sum((m[1] for m in members), Decimal('0'))
            gap = abs(target-total)
            similarity = min(m[5] for m in members)
            days = max(m[2] for m in members)
            return (gap, -similarity, days, ids, total, members)

        singles = sorted(option((m,)) for m in eligible)[:args.max_single]
        # Search within vendor groups, without consulting historical allocations.
        vendors = defaultdict(list)
        for m in eligible:
            if m[3] and m[1] <= target:
                vendors[m[3]].append(m)
        group_pool = sorted((m for rows in vendors.values() for m in rows), key=lambda m: (-m[5], abs(target-m[1]), m[2], m[0]))[:args.group_pool_size]
        group_vendors = defaultdict(list)
        for m in group_pool:
            group_vendors[m[3]].append(m)
        groups = sorted(option(members) for rows in group_vendors.values() for size in range(2, 6) for members in combinations(rows, size))[:args.max_group]
        for rank, (gap, neg_sim, days, ids, total, members) in enumerate(sorted(singles+groups), 1):
            payload = json.dumps(['MoteML', ctx.context_id, list(ids)], separators=(',', ':'))
            results.append(dict(zip(columns, ['MoteML', ctx.region, ctx.context_id, hashlib.sha256(payload.encode()).hexdigest(), 'ONE_TO_ONE' if len(ids)==1 else 'ONE_TO_MANY', json.dumps(ids), len(ids), currency, 'TRUE' if currency and all(m[4]==currency for m in members) else 'UNKNOWN', str(bank), str(total), str(gap), str(gap/target), days, round(-neg_sim, 6), 'PROVISIONAL', 'UNVERIFIED', 'DRAFT_PENDING_G0', rank])))
        stats.append({'context_id': ctx.context_id, 'region': ctx.region, 'eligible_ledger_count': len(eligible), 'single_candidates': len(singles), 'group_candidates': len(groups), 'total_candidates': len(singles)+len(groups), 'status': 'POOL_CREATED' if singles or groups else 'EMPTY_POOL'})
        if index % 250 == 0:
            print(f'Processed {index}/{len(contexts)}', flush=True)
    pool = pd.DataFrame(results, columns=columns)
    statistics = pd.DataFrame(stats)
    if contexts.empty or pool.empty or pool.candidate_id.duplicated().any():
        raise ValueError('Empty inputs/pool or duplicate candidate IDs')
    summary = {'source': 'MoteML', 'status': 'DRAFT_PENDING_G0', 'configuration': {'window_days': args.window_days, 'max_single': args.max_single, 'group_pool_size': args.group_pool_size, 'max_group': args.max_group, 'group_sizes': [2,3,4,5]}, 'total_contexts': len(contexts), 'contexts_with_candidates': int(statistics.total_candidates.gt(0).sum()), 'empty_contexts': int(statistics.total_candidates.eq(0).sum()), 'candidate_objects': len(pool), 'one_to_one_candidates': int(pool.candidate_type.eq('ONE_TO_ONE').sum()), 'one_to_many_candidates': int(pool.candidate_type.eq('ONE_TO_MANY').sum()), 'exact_amount_candidates': sum(Decimal(x)==0 for x in pool.amount_difference), 'invalid_ledger_rows': invalid_ledger, 'duplicate_candidate_ids': int(pool.candidate_id.duplicated().sum()), 'historical_reference_file_loaded': False, 'amount_basis': 'RECORDED_AMOUNT_NOT_OPEN_BALANCE', 'verified_labels_generated': 0, 'open_balance_verified': False, 'official_cutoff_verified': False, 'candidate_recall_measured': False, 'official_training_split': False}
    if partitioned:
        pool['split'] = pool.context_id.map(context_split)
        statistics['split'] = statistics.context_id.map(context_split)
        used = defaultdict(set)
        for row in pool.itertuples(index=False):
            for lid in json.loads(row.ledger_ids):
                if ledger_split.get(lid) != row.split:
                    raise ValueError('Cross-split candidate ledger')
                used[row.split].add(lid)
        checks = [{'split_a': a, 'split_b': b, 'check_type': 'candidate_ledger', 'overlap_count': len(used[a] & used[b])} for a, b in combinations(split_names, 2)]
        if any(row['overlap_count'] for row in checks):
            raise ValueError('Candidate ledger overlap')
        distribution = []
        for split in split_names:
            part = statistics[statistics.split.eq(split)]
            candidates = pool[pool.split.eq(split)]
            distribution.append({'split': split, 'contexts': len(part), 'contexts_with_candidates': int(part.total_candidates.gt(0).sum()), 'empty_contexts': int(part.total_candidates.eq(0).sum()), 'candidate_objects': len(candidates), 'one_to_one_candidates': int(candidates.candidate_type.eq('ONE_TO_ONE').sum()), 'one_to_many_candidates': int(candidates.candidate_type.eq('ONE_TO_MANY').sum()), 'unique_candidate_ledgers': len(used[split])})
        prepared = reports = base / 'splits' / 'week2_source_partition' / 'candidates'
        prepared.mkdir(parents=True, exist_ok=True)
        leakage_path = prepared / 'candidate_leakage_report.csv'
        pd.DataFrame(checks).to_csv(leakage_path, index=False, encoding='utf-8-sig')
        summary.update({'status': 'EXPLORATORY_NOT_OFFICIAL', 'split_distribution': distribution, 'candidate_ledger_overlap_checks': len(checks), 'cross_split_candidate_ledger_violations': 0, 'candidate_ledger_overlap_count': 0, 'input_sha256': input_hashes, 'official_test_contexts': 0, 'partition_uses_historical_reference_links': True})
    reports.mkdir(parents=True, exist_ok=True)
    pool.to_csv(prepared / 'draft_candidate_pool.csv', index=False, encoding='utf-8-sig')
    statistics.to_csv(prepared / 'candidate_context_statistics.csv', index=False, encoding='utf-8-sig')
    if partitioned:
        summary['output_sha256'] = {name: digest(prepared / name) for name in ['draft_candidate_pool.csv', 'candidate_context_statistics.csv', 'candidate_leakage_report.csv']}
    (reports / 'candidate_generation_summary.json').write_text(json.dumps(summary, indent=4), encoding='utf-8')
    print(json.dumps(summary, indent=4))


def run_generate_moteml_partitioned_candidates():
    run_generate_moteml_candidates(partitioned=True)


def run_generate_baltimore_candidates():
    """Amount-only exploratory search over published allocations, not open invoices."""
    import argparse
    import csv
    import hashlib
    import json
    from decimal import Decimal
    from itertools import combinations
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', required=True, type=Path)
    parser.add_argument('--max-single', type=int, default=20)
    parser.add_argument('--group-pool-size', type=int, default=12)
    parser.add_argument('--max-group', type=int, default=10)
    args = parser.parse_args()
    if min(args.max_single, args.group_pool_size, args.max_group) <= 0 or args.group_pool_size > 16:
        parser.error('Positive limits required; group pool size must not exceed 16')
    base = args.data_root / 'Baltimore'
    evidence = base / 'evidence'
    summary_path = evidence / 'baltimore_evidence_summary.json'
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    metadata = json.loads(summary_path.read_text(encoding='utf-8-sig'))
    if metadata['scope'] != 'BALTIMORE_EXTERNAL_DEVELOPMENT_EVIDENCE_NOT_OFFICIAL_TEST':
        raise ValueError('Unexpected evidence scope')
    hashes = {'baltimore_evidence_summary.json': digest(summary_path)}
    def load(name, key):
        path = evidence / name
        hashes[name] = digest(path)
        if hashes[name] != metadata['output_sha256'][name]:
            raise ValueError('Checksum mismatch: ' + name)
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        if not rows or any(not row[key] for row in rows) or len({row[key] for row in rows}) != len(rows):
            raise ValueError('Empty or duplicate IDs: ' + name)
        return rows
    contexts = load('payment_contexts.csv', 'context_id')
    allocations = load('allocation_records.csv', 'allocation_id')
    if len(contexts) != metadata['screened_contexts'] or len(allocations) != metadata['screened_allocation_rows']:
        raise ValueError('Evidence count mismatch')
    def positive(value):
        result = Decimal(value)
        if not result.is_finite() or result <= 0:
            raise ValueError('Invalid positive amount')
        return result
    ledger = []
    for row in allocations:
        if row['amount_status'] != 'RECORDED_PAYMENT_ALLOCATION_NOT_OPEN_BALANCE' or row['invoice_date'] or row['open_amount']:
            raise ValueError('Unexpected allocation semantics')
        ledger.append((row['allocation_id'], positive(row['recorded_allocated_amount'])))
    results, stats = [], []
    for context in sorted(contexts, key=lambda row: row['context_id']):
        if context['split'] != 'external_development_evidence' or context['currency'] or context['open_balance_status'] != 'UNVERIFIED' or context['cutoff_status'] != 'UNVERIFIED':
            raise ValueError('Unexpected context semantics')
        cid = context['context_id']
        target = positive(context['recorded_payment_amount'])
        def option(members):
            ids = tuple(sorted(m[0] for m in members))
            total = sum((m[1] for m in members), Decimal(0))
            return (abs(target-total), len(ids), ids, total)
        # No reference groups, invoice identities, or inferred dates enter the search.
        singles = sorted(option((m,)) for m in ledger)[:args.max_single]
        group_pool = sorted((m for m in ledger if m[1] <= target), key=lambda m: (abs(target-m[1]), m[0]))[:args.group_pool_size]
        groups = sorted(option(members) for size in range(2, 6) for members in combinations(group_pool, size))[:args.max_group]
        for rank, (gap, count, ids, total) in enumerate(sorted(singles+groups), 1):
            payload = json.dumps(['Baltimore', cid, ids], separators=(',', ':'))
            results.append(dict(source='Baltimore', region='baltimore', context_id=cid,
                candidate_id=hashlib.sha256(payload.encode()).hexdigest(), candidate_type='ONE_TO_ONE' if count==1 else 'ONE_TO_MANY',
                ledger_ids=json.dumps(ids), ledger_count=count, currency='', currency_match='UNKNOWN',
                bank_amount=str(target), ledger_total=str(total), amount_difference=str(gap), relative_amount_difference=str(gap/target),
                date_difference_days='', vendor_similarity='', cutoff_status='UNVERIFIED', open_balance_status='UNVERIFIED',
                candidate_status='ALLOCATION_PROXY_NOT_OFFICIAL', heuristic_rank=rank, split='external_development_evidence'))
        stats.append(dict(context_id=cid, eligible_ledger_count=len(ledger), single_candidates=len(singles), group_candidates=len(groups), total_candidates=len(singles)+len(groups)))
    if not results or len({r['candidate_id'] for r in results}) != len(results):
        raise ValueError('Empty pool or duplicate candidate IDs')
    for name, expected in hashes.items():
        if digest(evidence / name) != expected:
            raise ValueError('Input changed during generation: ' + name)
    out = base / 'candidate_preparation'
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in [('draft_candidate_pool.csv', results), ('candidate_context_statistics.csv', stats)]:
        with (out / name).open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    summary = dict(source='Baltimore', scope='EXTERNAL_DEVELOPMENT_ALLOCATION_PROXY_NOT_OFFICIAL_TEST',
        configuration=dict(max_single=args.max_single, group_pool_size=args.group_pool_size, max_group=args.max_group, group_sizes=[2,3,4,5]),
        total_contexts=len(contexts), contexts_with_candidates=sum(r['total_candidates']>0 for r in stats),
        candidate_objects=len(results), one_to_one_candidates=sum(r['ledger_count']==1 for r in results),
        one_to_many_candidates=sum(r['ledger_count']>1 for r in results), exact_amount_candidates=sum(Decimal(r['amount_difference'])==0 for r in results),
        duplicate_candidate_ids=0, historical_reference_file_loaded=False, amount_basis='RECORDED_PAYMENT_ALLOCATION_NOT_OPEN_BALANCE',
        date_filter_applied=False, realistic_open_ledger_pool_verified=False, cross_source_leakage_verified=False,
        official_labels=0, official_test_contexts=0, g0='PENDING', g1='NOT_COMPLETED', input_sha256=hashes,
        output_sha256={name:digest(out/name) for name in ['draft_candidate_pool.csv','candidate_context_statistics.csv']})
    (out/'candidate_generation_summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))


WORKFLOWS = {
    'generate_baltimore_candidates': run_generate_baltimore_candidates,
    'generate_moteml_partitioned_candidates': run_generate_moteml_partitioned_candidates,
    'generate_moteml_candidates': run_generate_moteml_candidates,
    'generate_benchrec_candidates': run_generate_benchrec_candidates,
    'generate_benchrec_candidates_v2': run_generate_benchrec_candidates_v2,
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
