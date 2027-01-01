"""Grouped week-one workflows. Select a workflow before its original CLI options."""
import sys

def run_prepare_group_split():
    import argparse
    import json
    import random
    import unicodedata
    from itertools import combinations
    from pathlib import Path

    import pandas as pd


    SEED = 42

    RATIOS = {
        "train": 0.70,
        "validation": 0.15,
        "test": 0.15
    }


    def read_table(path):

        return pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False,
            low_memory=False
        ).replace("", pd.NA)


    def normalize_entity(value):

        if pd.isna(value):
            raise ValueError("Missing entity name.")

        value = unicodedata.normalize(
            "NFKC", str(value)
        )

        value = " ".join(
            value.casefold().split()
        )

        if not value:
            raise ValueError("Empty entity name.")

        return value


    def prepare_moteml_split(data_root):

        base = data_root / "MoteML" / "transformed"

        bank = read_table(
            base / "bank_transactions.csv"
        )

        payments = read_table(
            base / "payment_references.csv"
        )

        refs = read_table(
            base / "matching_references.csv"
        )

        for table in [bank, payments, refs]:

            if table["context_id"].isna().any():
                raise ValueError("Missing context ID.")

            if table["context_id"].duplicated().any():
                raise ValueError("Duplicate context ID.")

        if not (
            set(bank["context_id"])
            == set(payments["context_id"])
            == set(refs["context_id"])
        ):
            raise ValueError("Context sets do not match.")

        data = bank[
            ["context_id", "region"]
        ].merge(
            payments[["context_id", "payee"]],
            on="context_id",
            validate="one_to_one"
        ).merge(
            refs[
                ["context_id", "reference_status"]
            ],
            on="context_id",
            validate="one_to_one"
        )

        # Exclude incomplete references from
        # the provisional split, not from raw data.
        eligible = data.loc[
            data["reference_status"].eq(
                "REFERENCES_PRESENT"
            )
        ].copy()

        excluded = data.loc[
            ~data["context_id"].isin(
                eligible["context_id"]
            )
        ].copy()

        eligible["entity_group"] = (
            eligible["payee"]
            .map(normalize_entity)
        )

        # Group identical normalized names across regions.
        group_sizes = (
            eligible.groupby("entity_group")
            .size()
            .to_dict()
        )

        groups = sorted(group_sizes)

        rng = random.Random(SEED)
        rng.shuffle(groups)

        # Assign large groups first.
        groups.sort(
            key=lambda group: group_sizes[group],
            reverse=True
        )

        total = len(eligible)

        targets = {
            name: total * ratio
            for name, ratio in RATIOS.items()
        }

        counts = {
            name: 0
            for name in RATIOS
        }

        assignments = {}

        for group in groups:

            selected = max(
                RATIOS,
                key=lambda name: (
                    targets[name] - counts[name]
                ) / targets[name]
            )

            assignments[group] = selected

            counts[selected] += group_sizes[group]

        eligible["split"] = (
            eligible["entity_group"]
            .map(assignments)
        )

        eligible["split_status"] = (
            "DRAFT_PENDING_G0"
        )

        eligible["seed"] = SEED

        if eligible["split"].isna().any():
            raise ValueError("Unassigned contexts.")

        if len(eligible) + len(excluded) != len(data):
            raise ValueError("Row count mismatch.")

        return eligible, excluded, refs


    def check_leakage(data, refs):

        context_sets = {}
        entity_sets = {}
        ledger_sets = {}

        ref_lookup = refs.set_index(
            "context_id"
        )["reference_ledger_ids"].to_dict()

        for split in RATIOS:

            part = data.loc[
                data["split"].eq(split)
            ]

            context_sets[split] = set(
                part["context_id"]
            )

            entity_sets[split] = set(
                part["entity_group"]
            )

            ledger_ids = set()

            for context_id in part["context_id"]:

                keys = json.loads(
                    ref_lookup[context_id]
                )

                ledger_ids.update(keys)

            ledger_sets[split] = ledger_ids

        results = []

        for left, right in combinations(RATIOS, 2):

            row = {
                "split_a": left,
                "split_b": right,
                "context_overlap": len(
                    context_sets[left]
                    & context_sets[right]
                ),
                "entity_overlap": len(
                    entity_sets[left]
                    & entity_sets[right]
                ),
                "reference_ledger_overlap": len(
                    ledger_sets[left]
                    & ledger_sets[right]
                )
            }

            results.append(row)

        report = pd.DataFrame(results)

        columns = [
            "context_overlap",
            "entity_overlap",
            "reference_ledger_overlap"
        ]

        passed = bool(
            report[columns].eq(0).all().all()
        )

        return report, passed


    def main():

        parser = argparse.ArgumentParser()

        parser.add_argument(
            "--data-root",
            type=Path,
            required=True
        )

        args = parser.parse_args()

        data, excluded, refs = (
            prepare_moteml_split(args.data_root)
        )

        leakage_report, passed = (
            check_leakage(data, refs)
        )

        summary = (
            data.groupby("split")
            .agg(
                contexts=("context_id", "size"),
                entity_groups=("entity_group", "nunique")
            )
            .reindex(RATIOS, fill_value=0)
            .reset_index()
        )

        summary["percentage"] = (
            summary["contexts"] / len(data) * 100
        ).round(2)

        summary["target_percentage"] = (
            summary["split"].map(RATIOS) * 100
        )

        output_dir = (
            args.data_root
            / "MoteML"
            / "splits"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        data[
            [
                "context_id",
                "region",
                "entity_group",
                "split",
                "split_status",
                "seed"
            ]
        ].sort_values(
            "context_id"
        ).to_csv(
            output_dir / "draft_split_assignments.csv",
            index=False,
            encoding="utf-8-sig"
        )

        excluded[
            ["context_id", "region", "reference_status"]
        ].to_csv(
            output_dir / "excluded_contexts.csv",
            index=False,
            encoding="utf-8-sig"
        )

        summary.to_csv(
            output_dir / "split_summary.csv",
            index=False,
            encoding="utf-8-sig"
        )

        leakage_report.to_csv(
            output_dir / "leakage_report.csv",
            index=False,
            encoding="utf-8-sig"
        )

        test_count = int(
            data["split"].eq("test").sum()
        )

        metadata = {
            "status": "DRAFT_PENDING_G0",
            "source": "MoteML",
            "seed": SEED,
            "target_ratios": RATIOS,
            "grouping": "normalized_payee_across_regions",
            "eligible_reference_contexts": len(data),
            "excluded_contexts": len(excluded),
            "test_contexts": test_count,
            "test_count_at_least_100": test_count >= 100,
            "checked_overlap_passed": passed,
            "official_training_split": False,
            "remaining_checks": [
                "Entity aliases",
                "Duplicate or paraphrased transactions",
                "Candidate ledger overlap",
                "Historical open balances",
                "Snapshot cutoff",
                "Ground truth approval",
                "Source license approval"
            ]
        }

        with (
            output_dir / "split_metadata.json"
        ).open("w", encoding="utf-8") as file:

            json.dump(
                metadata,
                file,
                ensure_ascii=False,
                indent=4
            )

        print("=" * 60)
        print("MOTEML DRAFT GROUP SPLIT")
        print("=" * 60)

        print("Random seed:", SEED)
        print("Eligible contexts:", len(data))
        print("Excluded contexts:", len(excluded))

        print(
            "Distinct entity groups:",
            data["entity_group"].nunique()
        )

        print("\nSPLIT DISTRIBUTION")
        print(summary.to_string(index=False))

        print("\nLEAKAGE CHECK")
        print(leakage_report.to_string(index=False))

        print("\nChecked overlap passed:", passed)
        print("Test contexts:", test_count)
        print("Test count >= 100:", test_count >= 100)

        print("\nOutput:", output_dir)
        print("Status: DRAFT_PENDING_G0")
        print("No training performed.")

        if not passed:
            raise RuntimeError(
                "Cross-split overlap detected."
            )


    main()


def run_audit_benchrec_split_groups():
    import argparse
    import json
    from collections import defaultdict
    from pathlib import Path

    import pandas as pd


    def read_csv(path):
        return pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False,
            low_memory=False
        )


    class UnionFind:

        def __init__(self, values):

            self.parent = {
                value: value for value in values
            }

            self.size = {
                value: 1 for value in values
            }

        def find(self, value):

            while self.parent[value] != value:

                self.parent[value] = self.parent[
                    self.parent[value]
                ]

                value = self.parent[value]

            return value

        def union(self, first, second):

            a = self.find(first)
            b = self.find(second)

            if a == b:
                return

            if self.size[a] < self.size[b]:
                a, b = b, a

            self.parent[b] = a
            self.size[a] += self.size[b]

        def components(self):

            groups = defaultdict(list)

            for value in sorted(self.parent):

                groups[self.find(value)].append(
                    value
                )

            return sorted(
                groups.values(),
                key=lambda group: (
                    -len(group),
                    group[0]
                )
            )


    def connect_owner(
        index,
        key,
        context_id,
        union_find
    ):

        if key in index:

            union_find.union(
                context_id,
                index[key]
            )

        else:

            index[key] = context_id


    def parse_ids(value):

        ids = json.loads(value)

        if (
            not isinstance(ids, list)
            or not ids
            or len(ids) != len(set(ids))
        ):
            raise ValueError(
                "Invalid ledger reference list."
            )

        return ids


    def describe_components(groups, total):

        sizes = [len(group) for group in groups]

        largest = max(sizes, default=0)

        return {
            "component_count": len(groups),
            "largest_component": largest,
            "largest_component_percent": (
                round(largest / total * 100, 4)
                if total else 0
            ),
            "single_context_components": sum(
                size == 1 for size in sizes
            ),
            "multi_context_components": sum(
                size > 1 for size in sizes
            ),
            "largest_10_component_sizes": sizes[:10]
        }


    def main():

        parser = argparse.ArgumentParser()

        parser.add_argument(
            "--data-root",
            required=True
        )

        args = parser.parse_args()

        base = Path(args.data_root) / "BenchRec"

        prepared = base / "candidate_preparation"
        reports = base / "reports"
        split_dir = base / "splits"

        reports.mkdir(
            parents=True,
            exist_ok=True
        )

        split_dir.mkdir(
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

        if contexts.empty:
            raise ValueError("No contexts.")

        if contexts["context_id"].duplicated().any():
            raise ValueError("Duplicate contexts.")

        if references["context_id"].duplicated().any():
            raise ValueError("Duplicate references.")

        if candidates["candidate_id"].duplicated().any():
            raise ValueError("Duplicate candidates.")

        context_ids = set(
            contexts["context_id"]
        )

        if "" in context_ids:
            raise ValueError("Empty context ID.")

        if context_ids != set(
            references["context_id"]
        ):
            raise ValueError(
                "Context/reference mismatch."
            )

        if not set(
            candidates["context_id"]
        ).issubset(context_ids):
            raise ValueError(
                "Unknown candidate context."
            )

        # Level 1:
        # Historical group and reference ledger links.

        reference_union = UnionFind(
            context_ids
        )

        historical_owner = {}
        reference_owner = {}

        reference_usage = defaultdict(set)

        for row in references.itertuples(
            index=False
        ):

            context_id = row.context_id

            if row.source_group_id:

                connect_owner(
                    historical_owner,
                    row.source_group_id,
                    context_id,
                    reference_union
                )

            for ledger_id in parse_ids(
                row.reference_ledger_ids
            ):

                reference_usage[
                    ledger_id
                ].add(context_id)

                connect_owner(
                    reference_owner,
                    ledger_id,
                    context_id,
                    reference_union
                )

        reference_groups = (
            reference_union.components()
        )

        # Level 2:
        # All reference and candidate ledger links.

        strict_union = UnionFind(
            context_ids
        )

        for group in reference_groups:

            for context_id in group[1:]:

                strict_union.union(
                    group[0],
                    context_id
                )

        ledger_owner = dict(
            reference_owner
        )

        candidate_usage = defaultdict(set)
        combined_usage = defaultdict(set)

        for ledger_id, owners in (
            reference_usage.items()
        ):

            combined_usage[
                ledger_id
            ].update(owners)

        for row in candidates.itertuples(
            index=False
        ):

            context_id = row.context_id

            for ledger_id in parse_ids(
                row.ledger_ids
            ):

                candidate_usage[
                    ledger_id
                ].add(context_id)

                combined_usage[
                    ledger_id
                ].add(context_id)

                connect_owner(
                    ledger_owner,
                    ledger_id,
                    context_id,
                    strict_union
                )

        strict_groups = (
            strict_union.components()
        )

        reference_mapping = {}

        for index, group in enumerate(
            reference_groups,
            start=1
        ):

            for context_id in group:

                reference_mapping[
                    context_id
                ] = f"REF_{index:06d}"

        strict_mapping = {}

        for index, group in enumerate(
            strict_groups,
            start=1
        ):

            for context_id in group:

                strict_mapping[
                    context_id
                ] = f"STRICT_{index:06d}"

        output = pd.DataFrame([
            {
                "source": "BenchRec",
                "context_id": context_id,
                "reference_component_id": (
                    reference_mapping[context_id]
                ),
                "strict_component_id": (
                    strict_mapping[context_id]
                ),
                "split": pd.NA,
                "entity_status": "UNVERIFIED",
                "review_status": "PENDING"
            }

            for context_id in sorted(context_ids)
        ])

        reference_stats = describe_components(
            reference_groups,
            len(context_ids)
        )

        strict_stats = describe_components(
            strict_groups,
            len(context_ids)
        )

        shared_reference_ledgers = sum(
            len(owners) > 1
            for owners in reference_usage.values()
        )

        shared_candidate_ledgers = sum(
            len(owners) > 1
            for owners in candidate_usage.values()
        )

        shared_combined_ledgers = sum(
            len(owners) > 1
            for owners in combined_usage.values()
        )

        largest = strict_stats[
            "largest_component"
        ]

        train_target = int(
            len(context_ids) * 0.70
        )

        minimum_test_contexts = 100

        summary = {
            "source": "BenchRec",
            "status": "DRAFT_PENDING_G0",
            "total_contexts": len(context_ids),
            "total_candidates": len(candidates),
            "unique_reference_ledgers": len(
                reference_usage
            ),
            "unique_candidate_ledgers": len(
                candidate_usage
            ),
            "shared_reference_ledgers": (
                shared_reference_ledgers
            ),
            "shared_candidate_ledgers": (
                shared_candidate_ledgers
            ),
            "shared_combined_ledgers": (
                shared_combined_ledgers
            ),
            "reference_group_components": (
                reference_stats
            ),
            "strict_ledger_components": (
                strict_stats
            ),
            "largest_component_exceeds_train_target": (
                largest > train_target
            ),
            "remaining_contexts_outside_largest_component": (
                len(context_ids) - largest
            ),
            "minimum_test_contexts": (
                minimum_test_contexts
            ),
            "entity_mapping_verified": False,
            "official_split_created": False,
            "cross_split_leakage_verified": False,
            "exploratory_contexts_eligible_for_final_test": False,
            "candidate_pool_modified": False
        }

        output_path = (
            split_dir
            / "draft_context_component_groups.csv"
        )

        report_path = (
            reports
            / "split_group_feasibility_summary.json"
        )

        output.to_csv(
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

        print("=" * 65)
        print("BENCHREC SPLIT GROUP FEASIBILITY")
        print("=" * 65)

        print("\n1. DATA OVERVIEW")
        print("Contexts:", len(context_ids))
        print("Candidates:", len(candidates))

        print("\n2. LEDGER OVERLAP")

        for key in [
            "unique_reference_ledgers",
            "unique_candidate_ledgers",
            "shared_reference_ledgers",
            "shared_candidate_ledgers",
            "shared_combined_ledgers"
        ]:

            print(f"{key}: {summary[key]}")

        print("\n3. REFERENCE GROUP COMPONENTS")

        for key, value in reference_stats.items():
            print(f"{key}: {value}")

        print("\n4. STRICT LEDGER COMPONENTS")

        for key, value in strict_stats.items():
            print(f"{key}: {value}")

        print("\n5. SPLIT FEASIBILITY")

        print("Target train contexts:", train_target)

        print(
            "Largest component exceeds train target:",
            summary[
                "largest_component_exceeds_train_target"
            ]
        )

        print(
            "Remaining contexts outside largest component:",
            summary[
                "remaining_contexts_outside_largest_component"
            ]
        )

        print("Entity mapping verified: False")
        print("Official split created: False")
        print("Final test eligibility: False")

        print("\n6. OUTPUT FILES")
        print(output_path)
        print(report_path)

        print("\n" + "=" * 65)
        print("SPLIT GROUP FEASIBILITY COMPLETED")
        print("No raw data modified.")
        print("No candidate pool modified.")
        print("No model training performed.")
        print("Status: DRAFT_PENDING_G0")
        print("=" * 65)


    main()


def run_prepare_benchrec_group_split():
    import argparse
    import hashlib
    import json
    import random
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


    def parse_ids(value):

        ids = json.loads(value)

        if (
            not isinstance(ids, list)
            or not ids
            or len(ids) != len(set(ids))
        ):
            raise ValueError("Invalid ledger ID list.")

        return set(ids)


    def sha256_file(path):

        digest = hashlib.sha256()

        with path.open("rb") as stream:

            for block in iter(
                lambda: stream.read(1024 * 1024),
                b""
            ):
                digest.update(block)

        return digest.hexdigest()


    def main():

        parser = argparse.ArgumentParser()

        parser.add_argument(
            "--data-root",
            required=True
        )

        parser.add_argument(
            "--seed",
            type=int,
            default=42
        )

        args = parser.parse_args()

        base = Path(args.data_root) / "BenchRec"

        prepared = base / "candidate_preparation"
        split_dir = base / "splits"
        reports = base / "reports"

        split_dir.mkdir(parents=True, exist_ok=True)
        reports.mkdir(parents=True, exist_ok=True)

        component_path = (
            split_dir
            / "draft_context_component_groups.csv"
        )

        context_path = (
            prepared / "draft_contexts.csv"
        )

        reference_path = (
            prepared / "draft_context_references.csv"
        )

        candidate_path = (
            prepared / "draft_candidate_pool_v2.csv"
        )

        label_path = (
            prepared / "draft_candidate_label_audit_v2.csv"
        )

        components = read_csv(component_path)
        contexts = read_csv(context_path)
        references = read_csv(reference_path)
        candidates = read_csv(candidate_path)
        labels = read_csv(label_path)

        for name, frame, key in [
            ("components", components, "context_id"),
            ("contexts", contexts, "context_id"),
            ("references", references, "context_id"),
            ("candidates", candidates, "candidate_id"),
            ("labels", labels, "candidate_id")
        ]:

            if frame.empty:
                raise ValueError(f"Empty file: {name}")

            if frame[key].duplicated().any():
                raise ValueError(f"Duplicate IDs: {name}")

            if frame[key].eq("").any():
                raise ValueError(f"Empty IDs: {name}")

        context_ids = set(contexts["context_id"])

        if context_ids != set(components["context_id"]):
            raise ValueError("Component/context mismatch.")

        if context_ids != set(references["context_id"]):
            raise ValueError("Reference/context mismatch.")

        if not set(candidates["context_id"]).issubset(
            context_ids
        ):
            raise ValueError("Unknown candidate context.")

        if set(candidates["candidate_id"]) != set(
            labels["candidate_id"]
        ):
            raise ValueError("Candidate/label mismatch.")

        if labels["relevance_label"].ne("").any():
            raise ValueError("Unexpected verified labels.")

        if components["strict_component_id"].eq("").any():
            raise ValueError("Missing strict component ID.")

        split_names = [
            "draft_train",
            "draft_validation",
            "draft_test"
        ]

        ratios = {
            "draft_train": 0.70,
            "draft_validation": 0.15,
            "draft_test": 0.15
        }

        total = len(context_ids)

        targets = {
            name: total * ratios[name]
            for name in split_names
        }

        # Keep all contexts belonging to a strict
        # connected component in the same partition.

        groups = []

        for group_id, group in components.groupby(
            "strict_component_id",
            sort=True
        ):

            groups.append((
                group_id,
                sorted(group["context_id"])
            ))

        rng = random.Random(args.seed)

        rng.shuffle(groups)

        groups.sort(
            key=lambda item: -len(item[1])
        )

        counts = {
            name: 0 for name in split_names
        }

        assignments = {}

        group_assignments = {}

        for group_id, members in groups:

            # Allocate to the partition with the
            # largest remaining relative deficit.

            chosen = max(
                split_names,
                key=lambda name: (
                    (
                        targets[name] - counts[name]
                    ) / targets[name]
                )
            )

            group_assignments[group_id] = chosen

            for context_id in members:

                if context_id in assignments:
                    raise ValueError(
                        "Context assigned twice."
                    )

                assignments[context_id] = chosen

            counts[chosen] += len(members)

        if set(assignments) != context_ids:
            raise ValueError("Incomplete split assignment.")

        output = components[
            [
                "source",
                "context_id",
                "reference_component_id",
                "strict_component_id"
            ]
        ].copy()

        output["split"] = (
            output["context_id"].map(assignments)
        )

        output["split_status"] = (
            "EXPLORATORY_NOT_OFFICIAL"
        )

        output["entity_status"] = "UNVERIFIED"

        output["official_test_eligible"] = False

        reference_split = references.copy()

        reference_split["split"] = (
            reference_split["context_id"].map(assignments)
        )

        candidate_split = candidates[
            [
                "context_id",
                "candidate_id",
                "ledger_ids",
                "candidate_type"
            ]
        ].copy()

        candidate_split["split"] = (
            candidate_split["context_id"].map(assignments)
        )

        candidate_label_split = candidate_split.merge(
            labels[
                [
                    "candidate_id",
                    "draft_label_status"
                ]
            ],
            on="candidate_id",
            how="left",
            validate="one_to_one"
        )

        if candidate_label_split[
            "draft_label_status"
        ].isna().any():
            raise ValueError("Missing draft label status.")

        # Build independent sets for leakage checks.

        sets = {}

        for name in split_names:

            ctx = output[
                output["split"] == name
            ]

            refs = reference_split[
                reference_split["split"] == name
            ]

            cands = candidate_split[
                candidate_split["split"] == name
            ]

            ref_ledgers = set()

            for value in refs["reference_ledger_ids"]:
                ref_ledgers.update(parse_ids(value))

            cand_ledgers = set()

            for value in cands["ledger_ids"]:
                cand_ledgers.update(parse_ids(value))

            sets[name] = {
                "context_id": set(ctx["context_id"]),
                "strict_component_id": set(
                    ctx["strict_component_id"]
                ),
                "historical_group_id": (
                    set(refs["source_group_id"]) - {""}
                ),
                "reference_ledger_id": ref_ledgers,
                "candidate_ledger_id": cand_ledgers,
                "combined_ledger_id": (
                    ref_ledgers | cand_ledgers
                ),
                "candidate_id": set(cands["candidate_id"])
            }

        leakage_rows = []

        for first, second in combinations(
            split_names, 2
        ):

            for check in sets[first]:

                overlap = (
                    sets[first][check]
                    & sets[second][check]
                )

                leakage_rows.append({
                    "split_a": first,
                    "split_b": second,
                    "check_type": check,
                    "overlap_count": len(overlap),
                    "passed": len(overlap) == 0
                })

        leakage = pd.DataFrame(leakage_rows)

        leakage_passed = bool(
            leakage["passed"].all()
        )

        if not leakage_passed:
            raise ValueError(
                "Cross-partition overlap detected."
            )

        # Summarize split distribution.

        summary_rows = []

        for name in split_names:

            refs = reference_split[
                reference_split["split"] == name
            ]

            cands = candidate_label_split[
                candidate_label_split["split"] == name
            ]

            summary_rows.append({
                "split": name,
                "contexts": counts[name],
                "context_percent": round(
                    counts[name] / total * 100, 4
                ),
                "strict_components": len(
                    sets[name]["strict_component_id"]
                ),
                "candidate_objects": len(cands),
                "one_to_one_references": int(
                    refs["reference_type"]
                    .eq("ONE_TO_ONE").sum()
                ),
                "one_to_many_references": int(
                    refs["reference_type"]
                    .eq("ONE_TO_MANY").sum()
                ),
                "historical_positive_candidates": int(
                    cands["draft_label_status"]
                    .eq(
                        "HISTORICAL_POSITIVE_CANDIDATE"
                    ).sum()
                ),
                "hard_negative_review_candidates": int(
                    cands["draft_label_status"]
                    .eq(
                        "HARD_NEGATIVE_REVIEW_CANDIDATE"
                    ).sum()
                ),
                "verified_labels": 0
            })

        distribution = pd.DataFrame(summary_rows)

        if distribution["contexts"].sum() != total:
            raise ValueError("Context count mismatch.")

        if distribution[
            "candidate_objects"
        ].sum() != len(candidates):
            raise ValueError("Candidate count mismatch.")

        output = output.sort_values("context_id")

        candidate_assignments = candidate_split[
            [
                "context_id",
                "candidate_id",
                "split"
            ]
        ].copy()

        candidate_assignments = (
            candidate_assignments.sort_values(
                ["context_id", "candidate_id"]
            )
        )

        assignment_path = (
            split_dir / "draft_split_assignments.csv"
        )

        candidate_assignment_path = (
            split_dir / "draft_candidate_split_assignments.csv"
        )

        distribution_path = (
            split_dir / "split_summary.csv"
        )

        leakage_path = (
            split_dir / "leakage_report.csv"
        )

        metadata_path = (
            split_dir / "split_metadata.json"
        )

        output.to_csv(
            assignment_path,
            index=False,
            encoding="utf-8-sig"
        )

        candidate_assignments.to_csv(
            candidate_assignment_path,
            index=False,
            encoding="utf-8-sig"
        )

        distribution.to_csv(
            distribution_path,
            index=False,
            encoding="utf-8-sig"
        )

        leakage.to_csv(
            leakage_path,
            index=False,
            encoding="utf-8-sig"
        )

        metadata = {
            "source": "BenchRec",
            "status": "DRAFT_PENDING_G0",
            "purpose": "exploratory_split_feasibility",
            "random_seed": args.seed,
            "grouping_method": (
                "strict_connected_components"
            ),
            "target_ratios": ratios,
            "total_contexts": total,
            "total_candidates": len(candidates),
            "total_components": len(groups),
            "split_distribution": summary_rows,
            "leakage_checks": len(leakage),
            "leakage_checks_passed": leakage_passed,
            "total_detected_overlap": int(
                leakage["overlap_count"].sum()
            ),
            "draft_test_contexts": counts["draft_test"],
            "draft_test_at_least_100": (
                counts["draft_test"] >= 100
            ),
            "entity_mapping_verified": False,
            "duplicate_text_audit_completed": False,
            "official_training_split": False,
            "official_test_contexts": 0,
            "official_test_eligible": False,
            "verified_labels": 0,
            "input_sha256": {
                "components": sha256_file(component_path),
                "contexts": sha256_file(context_path),
                "references": sha256_file(reference_path),
                "candidates": sha256_file(candidate_path),
                "labels": sha256_file(label_path)
            },
            "output_sha256": {
                "context_assignments": sha256_file(
                    assignment_path
                ),
                "candidate_assignments": sha256_file(
                    candidate_assignment_path
                ),
                "split_summary": sha256_file(
                    distribution_path
                ),
                "leakage_report": sha256_file(
                    leakage_path
                )
            }
        }

        metadata_path.write_text(
            json.dumps(
                metadata,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        print("=" * 65)
        print("BENCHREC DRAFT GROUP SPLIT")
        print("=" * 65)

        print("\n1. INPUT OVERVIEW")
        print("Contexts:", total)
        print("Candidates:", len(candidates))
        print("Strict components:", len(groups))
        print("Random seed:", args.seed)

        print("\n2. SPLIT DISTRIBUTION")
        print(distribution.to_string(index=False))

        print("\n3. LEAKAGE CHECKS")
        print(leakage.to_string(index=False))

        print("\n4. VALIDATION")
        print("Leakage checks:", len(leakage))
        print("All ID checks passed:", leakage_passed)
        print(
            "Total detected overlap:",
            metadata["total_detected_overlap"]
        )
        print(
            "Draft test contexts:",
            counts["draft_test"]
        )
        print(
            "Draft test at least 100:",
            metadata["draft_test_at_least_100"]
        )
        print("Entity mapping verified: False")
        print("Official test contexts: 0")
        print("Verified labels: 0")

        print("\n5. OUTPUT FILES")

        for path in [
            assignment_path,
            candidate_assignment_path,
            distribution_path,
            leakage_path,
            metadata_path
        ]:
            print(path)

        print("\n" + "=" * 65)
        print("DRAFT GROUP SPLIT COMPLETED")
        print("No raw data modified.")
        print("No candidate pool modified.")
        print("No model training performed.")
        print("Official training split: False")
        print("Status: DRAFT_PENDING_G0")
        print("=" * 65)


    main()


def run_prepare_moteml_group_split():
    """Audit connected groups before any sampling or model training."""
    import argparse
    import hashlib
    import json
    import random
    import re
    from collections import defaultdict
    from itertools import combinations
    from pathlib import Path
    import pandas as pd

    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    base = args.data_root / 'MoteML'
    prepared = base / 'candidate_preparation'
    transformed = base / 'transformed'
    paths = {
        'contexts': prepared / 'draft_contexts.csv',
        'candidates': prepared / 'draft_candidate_pool.csv',
        'labels': prepared / 'draft_candidate_label_audit.csv',
        'references': transformed / 'matching_references.csv',
        'ledger': transformed / 'ledger_invoices.csv',
        'payments': transformed / 'payment_references.csv',
    }
    def read(name, key):
        frame = pd.read_csv(paths[name], dtype=str, keep_default_na=False)
        if frame.empty or frame[key].eq('').any() or frame[key].duplicated().any():
            raise ValueError(f'Invalid IDs: {name}')
        return frame

    def normalize(value):
        return re.sub(r'\s*&\s*', '&', ' '.join(value.upper().split()))

    contexts = read('contexts', 'context_id')
    candidates = read('candidates', 'candidate_id')
    labels = read('labels', 'candidate_id')
    refs = read('references', 'context_id')
    ledger = read('ledger', 'ledger_id')
    payments = read('payments', 'context_id')
    ids = set(contexts.context_id)
    if ids != set(refs.context_id) or ids != set(payments.context_id) or not set(candidates.context_id) <= ids:
        raise ValueError('Context mismatch')
    if set(zip(candidates.candidate_id, candidates.context_id)) != set(zip(labels.candidate_id, labels.context_id)):
        raise ValueError('Candidate/label mismatch')
    if labels.relevance_label.ne('').any():
        raise ValueError('Unexpected verified labels')
    regions = contexts.set_index('context_id').region.to_dict()
    ledger_regions = ledger.set_index('ledger_id').region.to_dict()
    lookup = defaultdict(list)
    for row in ledger.itertuples(index=False):
        lookup[(row.region, normalize(row.vendor), row.invoice_id)].append(row.ledger_id)
    if any(len(v) != 1 for v in lookup.values()):
        raise ValueError('Normalized invoice key collision')
    reference_sets = {}
    entities = defaultdict(set)
    for row in refs.itertuples(index=False):
        if row.region != regions[row.context_id]:
            raise ValueError('Reference region mismatch')
        vendor = normalize(row.reference_vendor)
        invoice_ids = [v.strip() for v in row.reference_invoice_ids.split(';')]
        keys = [lookup.get((row.region, vendor, v), []) for v in invoice_ids]
        if not vendor or not all(invoice_ids) or len(set(invoice_ids)) != len(invoice_ids) or not all(len(v) == 1 for v in keys):
            raise ValueError(f'Unresolved reference: {row.context_id}')
        reference_sets[row.context_id] = {v[0] for v in keys}
        entities[row.context_id].add(vendor)
    for row in payments.itertuples(index=False):
        name = normalize(row.payee)
        if not name:
            raise ValueError('Missing payee')
        entities[row.context_id].add(name)
    candidate_sets = defaultdict(set)
    for row in candidates.itertuples(index=False):
        members = json.loads(row.ledger_ids)
        if not isinstance(members, list) or not members or len(set(members)) != len(members):
            raise ValueError('Invalid candidate ledger list')
        if any(ledger_regions.get(v) != regions[row.context_id] for v in members):
            raise ValueError('Unknown or cross-region ledger')
        candidate_sets[row.context_id].update(members)

    # Connected components: shared entity names or any shared ledger.
    parent = {v: v for v in ids}
    size = dict.fromkeys(ids, 1)
    def find(v):
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a
            size[a] += size[b]
    owners = {}
    for ctx in sorted(ids):
        keys = [('entity', v) for v in sorted(entities[ctx])]
        keys += [('ledger', v) for v in sorted(reference_sets[ctx] | candidate_sets[ctx])]
        for key in keys:
            union(ctx, owners.setdefault(key, ctx))
    groups = defaultdict(list)
    for ctx in sorted(ids):
        groups[find(ctx)].append(ctx)
    members = sorted(groups.values(), key=lambda v: (-len(v), v[0]))
    ratios = {'draft_train': .70, 'draft_validation': .15, 'draft_test': .15}
    counts = dict.fromkeys(ratios, 0)
    assignments, components = {}, {}
    ordered = list(enumerate(members, 1))
    random.Random(args.seed).shuffle(ordered)
    ordered.sort(key=lambda v: -len(v[1]))
    for number, group in ordered:
        split = max(ratios, key=lambda s: 1 - counts[s] / (len(ids) * ratios[s]))
        counts[split] += len(group)
        for ctx in group:
            assignments[ctx] = split
            components[ctx] = f'STRICT_{number:06d}'
    output = pd.DataFrame([{'context_id': ctx, 'region': regions[ctx], 'strict_component_id': components[ctx], 'split': assignments[ctx], 'split_status': 'EXPLORATORY_NOT_OFFICIAL'} for ctx in sorted(ids)])
    candidate_output = candidates[['context_id', 'candidate_id']].copy()
    candidate_output['split'] = candidate_output.context_id.map(assignments)
    sets = {}
    distribution = []
    for split in ratios:
        part = {ctx for ctx in ids if assignments[ctx] == split}
        ref_ids = set().union(*(reference_sets[ctx] for ctx in part))
        cand_ids = set().union(*(candidate_sets[ctx] for ctx in part))
        sets[split] = {'context': part, 'component': {components[ctx] for ctx in part}, 'entity': set().union(*(entities[ctx] for ctx in part)), 'reference_ledger': ref_ids, 'candidate_ledger': cand_ids, 'combined_ledger': ref_ids | cand_ids, 'candidate': set(candidate_output.loc[candidate_output.split.eq(split), 'candidate_id'])}
        statuses = labels.loc[labels.context_id.isin(part), 'draft_label_status'].value_counts()
        distribution.append({'split': split, 'contexts': len(part), 'context_percent': round(100*len(part)/len(ids), 4), 'candidate_objects': len(sets[split]['candidate']), 'historical_positive_candidates': int(statuses.get('HISTORICAL_POSITIVE_CANDIDATE', 0)), 'hard_negative_review_candidates': int(statuses.get('HARD_NEGATIVE_REVIEW_CANDIDATE', 0))})
    checks = [{'split_a': a, 'split_b': b, 'check_type': key, 'overlap_count': len(sets[a][key] & sets[b][key])} for a,b in combinations(ratios, 2) for key in sets[a]]
    overlap = sum(v['overlap_count'] for v in checks)
    if overlap or sum(counts.values()) != len(ids):
        raise ValueError('Split consistency failure')
    # Do not present empty or highly imbalanced partitions as a usable split.
    feasible = all(counts[s] > 0 and abs(counts[s]/len(ids)-ratios[s]) <= .02 for s in ratios) and counts['draft_test'] >= 100
    out = base / 'splits' / 'week2_strict'
    out.mkdir(parents=True, exist_ok=True)
    files = {'context_assignments': output, 'candidate_assignments': candidate_output, 'split_summary': pd.DataFrame(distribution), 'leakage_report': pd.DataFrame(checks)}
    for name, frame in files.items():
        frame.to_csv(out / f'{name}.csv', index=False, encoding='utf-8-sig')
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    summary = {'source': 'MoteML', 'status': 'DRAFT_PENDING_G0', 'seed': args.seed, 'total_contexts': len(ids), 'total_candidates': len(candidates), 'strict_components': len(members), 'largest_component': len(members[0]), 'largest_component_percent': round(100*len(members[0])/len(ids), 4), 'largest_10_component_sizes': [len(v) for v in members[:10]], 'split_distribution': distribution, 'leakage_checks': len(checks), 'total_detected_overlap': overlap, 'all_checked_id_overlaps_zero': overlap == 0, 'all_partitions_nonempty': all(counts.values()), 'target_split_feasible_by_greedy_assignment': feasible, 'ratio_tolerance_percentage_points': 2, 'draft_test_at_least_100': counts['draft_test'] >= 100, 'entity_aliases_fully_verified': False, 'duplicate_paraphrase_audit_completed': False, 'official_training_split': False, 'official_test_contexts': 0, 'resampling_performed': False, 'input_sha256': {k: digest(v) for k,v in paths.items()}, 'output_sha256': {k: digest(out / f'{k}.csv') for k in files}}
    (out / 'split_metadata.json').write_text(json.dumps(summary, indent=4), encoding='utf-8')
    print('MOTEML WEEK 2 STRICT GROUP SPLIT')
    print(json.dumps(summary, indent=4))
    print('Output:', out)


def run_prepare_moteml_source_split():
    """Exploratory source partition; never an official holdout."""
    import argparse
    import hashlib
    import json
    import random
    import re
    import unicodedata
    from collections import defaultdict
    from itertools import combinations
    from pathlib import Path
    import pandas as pd

    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    base = args.data_root / 'MoteML'
    paths = {name: base / 'transformed' / filename for name, filename in {
        'bank': 'bank_transactions.csv', 'payments': 'payment_references.csv',
        'references': 'matching_references.csv', 'ledger': 'ledger_invoices.csv'
    }.items()}
    def read(name, key):
        frame = pd.read_csv(paths[name], dtype=str, keep_default_na=False)
        if frame.empty or frame[key].eq('').any() or frame[key].duplicated().any():
            raise ValueError(f'Invalid IDs: {name}')
        return frame

    def normalize(value):
        name = re.sub(r'\s*&\s*', '&', ' '.join(value.upper().split()))
        if not name:
            raise ValueError('Missing entity name')
        return name

    bank = read('bank', 'context_id')
    payments = read('payments', 'context_id')
    refs = read('references', 'context_id')
    ledger = read('ledger', 'ledger_id')
    ids = set(bank.context_id)
    if ids != set(payments.context_id) or ids != set(refs.context_id):
        raise ValueError('Context sets differ')
    regions = bank.set_index('context_id').region.to_dict()
    payees = payments.set_index('context_id').payee.map(normalize).to_dict()
    ledger['entity_group'] = ledger.vendor.map(normalize)
    lookup = {}
    for row in ledger.itertuples(index=False):
        key = (row.region, row.entity_group, row.invoice_id)
        if key in lookup or not row.invoice_id:
            raise ValueError('Invalid or duplicate normalized invoice key')
        lookup[key] = row.ledger_id
    parent = {v: v for v in set(payees.values()) | set(ledger.entity_group)}
    def find(v):
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[max(a, b)] = min(a, b)
    # Conservative grouping only: keep invoice lookup keys unchanged.
    def alias_key(value):
        words = re.sub(r'[^\w]+', ' ', unicodedata.normalize('NFKC', value).casefold()).split()
        while len(words) > 1 and words[-1] in {'llc', 'inc', 'corp', 'corporation', 'ltd', 'limited', 'co', 'company'}:
            words.pop()
        return ' '.join(words)

    alias_owners = {}
    alias_merges = 0
    for name in sorted(parent):
        key = alias_key(name)
        if not key:
            raise ValueError('Empty entity grouping key')
        owner = alias_owners.setdefault(key, name)
        if find(owner) != find(name):
            union(owner, name)
            alias_merges += 1
    reference_sets = {}
    for row in payments.itertuples(index=False):
        if row.region != regions[row.context_id]:
            raise ValueError('Payment region mismatch')
    for row in refs.itertuples(index=False):
        if row.region != regions[row.context_id]:
            raise ValueError('Reference region mismatch')
        vendor = normalize(row.reference_vendor)
        invoice_ids = [v.strip() for v in row.reference_invoice_ids.split(';')]
        keys = [(row.region, vendor, v) for v in invoice_ids]
        if not all(invoice_ids) or len(set(invoice_ids)) != len(invoice_ids) or not all(k in lookup for k in keys):
            raise ValueError(f'Unresolved reference: {row.context_id}')
        reference_sets[row.context_id] = {lookup[k] for k in keys}
        union(payees[row.context_id], vendor)
    groups = defaultdict(list)
    for ctx in sorted(ids):
        groups[find(payees[ctx])].append(ctx)
    ratios = {'draft_train': .70, 'draft_validation': .15, 'draft_test': .15}
    counts = dict.fromkeys(ratios, 0)
    ordered = sorted(groups)
    random.Random(args.seed).shuffle(ordered)
    ordered.sort(key=lambda v: -len(groups[v]))
    assignments = {}
    for group in ordered:
        split = max(ratios, key=lambda s: 1 - counts[s] / (len(ids)*ratios[s]))
        assignments[group] = split
        counts[split] += len(groups[group])
    # Ledger-only entities are assigned deterministically without using labels.
    for group in sorted({find(v) for v in parent} - set(assignments)):
        assignments[group] = random.Random(f'{args.seed}:{group}').choices(list(ratios), weights=list(ratios.values()))[0]
    context_output = pd.DataFrame([{'context_id': ctx, 'region': regions[ctx], 'entity_group': find(payees[ctx]), 'split': assignments[find(payees[ctx])]} for ctx in sorted(ids)])
    ledger_output = ledger[['ledger_id', 'region', 'entity_group']].copy()
    ledger_output['entity_group'] = ledger_output.entity_group.map(find)
    ledger_output['split'] = ledger_output.entity_group.map(assignments)
    ledger_output = ledger_output.sort_values('ledger_id')
    sets, distribution = {}, []
    for split in ratios:
        c = context_output[context_output.split.eq(split)]
        l = ledger_output[ledger_output.split.eq(split)]
        ref_ids = set().union(*(reference_sets[v] for v in c.context_id))
        if not ref_ids <= set(l.ledger_id):
            raise ValueError('Reference outside assigned ledger partition')
        sets[split] = {'context': set(c.context_id), 'entity': set(c.entity_group) | set(l.entity_group), 'ledger': set(l.ledger_id), 'reference_ledger': ref_ids}
        distribution.append({'split': split, 'contexts': len(c), 'context_percent': round(100*len(c)/len(ids), 4), 'ledger_rows': len(l), 'entity_groups': len(sets[split]['entity'])})
    checks = [{'split_a': a, 'split_b': b, 'check_type': k, 'overlap_count': len(sets[a][k] & sets[b][k])} for a,b in combinations(ratios, 2) for k in sets[a]]
    overlap = sum(v['overlap_count'] for v in checks)
    if overlap:
        raise ValueError('Cross-partition overlap')
    feasible = all(counts[s] > 0 and abs(counts[s]/len(ids)-ratios[s]) <= .02 for s in ratios) and counts['draft_test'] >= 100
    out = base / 'splits' / 'week2_source_partition'
    if out.exists():
        raise FileExistsError('Archive the previous source partition before rebuilding.')
    out.mkdir(parents=True, exist_ok=False)
    files = {'context_assignments': context_output, 'ledger_assignments': ledger_output, 'split_summary': pd.DataFrame(distribution), 'leakage_report': pd.DataFrame(checks)}
    for name, frame in files.items():
        frame.to_csv(out / f'{name}.csv', index=False, encoding='utf-8-sig')
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    summary = {'status': 'EXPLORATORY_NOT_OFFICIAL', 'seed': args.seed, 'total_contexts': len(ids), 'total_ledger_rows': len(ledger), 'context_components': len(groups), 'largest_component': max(map(len, groups.values())), 'split_distribution': distribution, 'leakage_checks': len(checks), 'total_detected_overlap': overlap, 'source_partition_feasible': feasible, 'ratio_tolerance_percentage_points': 2, 'candidate_leakage_checked': False, 'entity_aliases_fully_verified': False, 'duplicate_paraphrase_audit_completed': False, 'official_training_split': False, 'official_test_contexts': 0, 'input_sha256': {k: digest(v) for k,v in paths.items()}, 'output_sha256': {k: digest(out / f'{k}.csv') for k in files}}
    summary['entity_grouping_policy'] = 'conservative_punctuation_and_legal_suffix_aliases'
    summary['alias_group_merges'] = alias_merges
    summary['invoice_lookup_policy_unchanged'] = True
    (out / 'split_metadata.json').write_text(json.dumps(summary, indent=4), encoding='utf-8')
    print('MOTEML SOURCE PARTITION FEASIBILITY')
    print(json.dumps(summary, indent=4))
    print('Output:', out)


def run_audit_moteml_partition_leakage():
    """Screen potential leakage without changing the exploratory partitions."""
    import argparse
    import hashlib
    import json
    import re
    import unicodedata
    from decimal import Decimal
    from difflib import SequenceMatcher
    from itertools import combinations
    from pathlib import Path
    import pandas as pd

    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, required=True)
    args = parser.parse_args()
    base = args.data_root / 'MoteML'
    folder = base / 'splits' / 'week2_source_partition'
    cand = folder / 'candidates'
    review = folder / 'review_preparation'
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    def load(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    inputs = {}
    def checked(path, expected):
        actual = digest(path)
        if actual != expected:
            raise ValueError(f'Checksum mismatch: {path.name}')
        inputs[str(path.relative_to(base))] = actual
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    meta = load(folder / 'split_metadata.json')
    audit = load(cand / 'candidate_coverage_summary.json')
    prep = load(review / 'review_preparation_summary.json')
    assignments = checked(folder / 'context_assignments.csv', meta['output_sha256']['context_assignments'])
    ledger_assign = checked(folder / 'ledger_assignments.csv', meta['output_sha256']['ledger_assignments'])
    bank = checked(base / 'transformed/bank_transactions.csv', meta['input_sha256']['bank'])
    ledger = checked(base / 'transformed/ledger_invoices.csv', meta['input_sha256']['ledger'])
    payments = checked(base / 'transformed/payment_references.csv', meta['input_sha256']['payments'])
    refs = checked(base / 'transformed/matching_references.csv', meta['input_sha256']['references'])
    queue = checked(review / 'train_review_queue.csv', prep['output_sha256']['train_review_queue.csv'])
    key = checked(review / 'train_selection_key.csv', prep['output_sha256']['train_selection_key.csv'])
    labels = checked(cand / 'draft_candidate_label_audit.csv', audit['output_sha256']['draft_candidate_label_audit.csv'])
    pool = checked(cand / 'draft_candidate_pool.csv', audit['input_sha256']['draft_candidate_pool.csv'])
    for frame, col in [(assignments,'context_id'),(bank,'context_id'),(payments,'context_id'),(refs,'context_id'),(ledger,'ledger_id'),(ledger_assign,'ledger_id'),(queue,'candidate_id'),(key,'candidate_id'),(labels,'candidate_id'),(pool,'candidate_id')]:
        if frame.empty or frame[col].eq('').any() or frame[col].duplicated().any():
            raise ValueError(f'Invalid IDs: {col}')
    if not set(assignments.context_id) == set(bank.context_id) == set(payments.context_id) == set(refs.context_id) or set(ledger.ledger_id) != set(ledger_assign.ledger_id):
        raise ValueError('Source assignment mismatch')
    mapping = assignments.set_index('context_id').split
    for frame in (queue, labels, pool):
        if not frame.split.eq(frame.context_id.map(mapping)).all():
            raise ValueError('Split mismatch')
    if len(queue) != prep['selected_pairs'] or not queue.split.eq('draft_train').all() or set(queue.candidate_id) != set(key.candidate_id):
        raise ValueError('Review queue mismatch')
    cols = ['candidate_id','context_id','draft_label_status']
    if set(map(tuple,key[cols].values)) != set(map(tuple,labels.loc[labels.candidate_id.isin(key.candidate_id),cols].values)):
        raise ValueError('Selection key mismatch')
    if set(zip(queue.candidate_id,queue.context_id)) != set(zip(key.candidate_id,key.context_id)) or set(zip(pool.candidate_id,pool.context_id)) != set(zip(labels.candidate_id,labels.context_id)):
        raise ValueError('Candidate context mismatch')
    if key.draft_label_status.value_counts().to_dict() != prep['selection_distribution']:
        raise ValueError('Selection distribution mismatch')
    if queue.relevance_label.ne('').any() or queue.is_hard_negative.ne('').any():
        raise ValueError('Expected original pending review queue')
    def norm(value):
        return ' '.join(re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKC',value).casefold()).split())
    def alias(value):
        words = norm(value).split()
        while len(words)>1 and words[-1] in {'llc','inc','corp','corporation','ltd','limited','co','company'}:
            words.pop()
        return ' '.join(words)
    entities = set()
    for frame, name in [(payments,'payee'),(refs,'reference_vendor')]:
        entities.update((v, mapping[c]) for c,v in zip(frame.context_id,frame[name]))
    lm = ledger_assign.set_index('ledger_id').split
    entities.update((v,lm[c]) for c,v in zip(ledger.ledger_id,ledger.vendor))
    names = [(v,s,alias(v)) for v,s in sorted(entities) if alias(v)]
    flags = []
    for (a,sa,na),(b,sb,nb) in combinations(names,2):
        if sa == sb: continue
        if na == nb:
            reason, score = 'NORMALIZED_ALIAS',1.0
        elif min(len(na),len(nb)) >= 8 and min(len(na),len(nb))/max(len(na),len(nb)) >= .90:
            score = SequenceMatcher(None,na,nb,autojunk=False).ratio()
            if score < .90: continue
            reason = 'SIMILAR_ENTITY_NAME'
        else: continue
        flags.append({'name_a':a,'split_a':sa,'name_b':b,'split_b':sb,'reason':reason,'similarity':round(score,4)})
    # Block by amount to avoid flagging unrelated recurring vendor descriptions alone.
    bank['split'] = bank.context_id.map(mapping)
    bank['amount_key'] = bank.amount.map(lambda v: str(Decimal(v).normalize()))
    bank['text_key'] = bank.description.map(norm)
    duplicates = []
    for _,group in bank.groupby('amount_key'):
        for a,b in combinations(group.itertuples(index=False),2):
            if a.split == b.split or not a.text_key or not b.text_key: continue
            days = abs((pd.Timestamp(a.transaction_date)-pd.Timestamp(b.transaction_date)).days)
            if days > 3: continue
            score = SequenceMatcher(None,a.text_key,b.text_key,autojunk=False).ratio()
            if score < .90: continue
            duplicates.append({'context_a':a.context_id,'split_a':a.split,'context_b':b.context_id,'split_b':b.split,'date_gap_days':days,'similarity':round(score,4),'reason':'EXACT_SIGNATURE' if days==0 and a.text_key==b.text_key else 'NEAR_SIGNATURE'})
    out = folder / 'extended_leakage_audit'
    out.mkdir(parents=True, exist_ok=True)
    files = {'entity_alias_review.csv':pd.DataFrame(flags,columns=['name_a','split_a','name_b','split_b','reason','similarity']), 'transaction_duplicate_review.csv':pd.DataFrame(duplicates,columns=['context_a','split_a','context_b','split_b','date_gap_days','similarity','reason'])}
    for name,frame in files.items():
        frame.to_csv(out/name,index=False,encoding='utf-8-sig')
    summary = {'status':'SCREENING_ONLY_NOT_OFFICIAL','contexts':len(bank),'ledger_rows':len(ledger),'review_pairs':len(queue),'review_contexts':int(queue.context_id.nunique()),'review_queue_consistent':True,'entity_alias_flags':len(flags),'transaction_duplicate_flags':len(duplicates),'exact_signature_flags':sum(v['reason']=='EXACT_SIGNATURE' for v in duplicates),'near_signature_flags':sum(v['reason']=='NEAR_SIGNATURE' for v in duplicates),'similarity_threshold':.90,'transaction_date_window_days':3,'screening_scope':'normalized names and equal-amount transactions within three days; not semantic paraphrase detection','entity_aliases_fully_verified':False,'duplicate_paraphrase_audit_completed':False,'official_training_split':False,'official_test_contexts':0,'verified_labels_generated':0,'input_sha256':inputs,'output_sha256':{name:digest(out/name) for name in files}}
    (out/'extended_leakage_summary.json').write_text(json.dumps(summary,indent=4),encoding='utf-8')
    print(json.dumps(summary,indent=4))
    print('Output:',out)


def run_audit_cross_source_leakage():
    """Screen observable cross-source similarities; never certify independence."""
    import argparse
    import csv
    import hashlib
    import json
    from collections import defaultdict
    from datetime import datetime, timezone, date, timedelta
    from decimal import Decimal
    from itertools import combinations
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, required=True)
    args = parser.parse_args()
    root = args.data_root
    hashes = {}

    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def checked(path, expected=None):
        value = digest(path)
        if expected is not None and value != expected:
            raise ValueError(f'Checksum mismatch: {path}')
        hashes[path.relative_to(root).as_posix()] = value
        return path

    def read(path, expected=None):
        with checked(path, expected).open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def load(path):
        return json.loads(checked(path).read_text(encoding='utf-8-sig'))

    def amount(value):
        n = Decimal(value)
        if not n.is_finite():
            raise ValueError('Non-finite amount')
        return abs(n)

    def day(value):
        return date.fromisoformat(value[:10])

    def add(index, key, record):
        if not key or key in index:
            raise ValueError(f'Missing or duplicate ID: {key}')
        index[key] = record

    m = root / 'MoteML'
    partition = m / 'splits/week2_source_partition'
    meta = load(partition / 'split_metadata.json')
    m_rows = read(m / 'transformed/bank_transactions.csv', meta['input_sha256']['bank'])
    assignments = read(partition / 'context_assignments.csv', meta['output_sha256']['context_assignments'])
    splits = {}
    for r in assignments:
        add(splits, r['context_id'], r['split'])
    if set(splits.values()) - {'draft_train', 'draft_validation', 'draft_test'}:
        raise ValueError('Invalid MoteML partition')
    mot = {}
    for r in m_rows:
        add(mot, r['context_id'], (amount(r['amount']), day(r['transaction_date']), splits[r['context_id']]))
    if set(mot) != set(splits):
        raise ValueError('MoteML context assignment mismatch')

    b = root / 'Baltimore'
    evidence = b / 'evidence'
    summary = load(evidence / 'baltimore_evidence_summary.json')
    for name, expected in summary['input_sha256'].items():
        checked(b / 'raw' / name, expected)
    for name, expected in summary['output_sha256'].items():
        checked(evidence / name, expected)
    balt = {}
    for r in read(evidence / 'payment_contexts.csv', summary['output_sha256']['payment_contexts.csv']):
        if r['split'] != 'external_development_evidence':
            raise ValueError('Unexpected Baltimore split')
        d = datetime.fromtimestamp(int(r['payment_date_epoch_ms']) / 1000, timezone.utc).date()
        add(balt, r['context_id'], (amount(r['recorded_payment_amount']), d, r['split']))
    if len(balt) != summary['screened_contexts']:
        raise ValueError('Baltimore context count mismatch')

    # Read both previously explored BenchRec partitions, not just selected contexts.
    bench = {}
    bench_skipped = 0
    for part in ('train', 'eval'):
        path = root / 'BenchRec/raw' / f'BenchRec_cash_v1.0_{part}.csv'
        for r in read(path):
            key = r['B_id'].strip()
            if not key:
                continue
            if not r['B_amount'].strip() or not r['B_valueDate'].strip():
                bench_skipped += 1
                continue
            try:
                record = (amount(r['B_amount']), day(r['B_valueDate']), part)
            except (ValueError, ArithmeticError):
                bench_skipped += 1
                continue
            add(bench, part + ':' + key, record)
    sources = {'BenchRec': bench, 'MoteML': mot, 'Baltimore': balt}
    if any(not rows for rows in sources.values()):
        raise ValueError('Empty source')
    # Amount and date only. Equal values are review flags, not proof of duplication.
    flags, comparisons = [], []
    for left, right in combinations(sources, 2):
        a, c = sources[left], sources[right]
        lookup = defaultdict(list)
        for key, (value, d, split) in c.items():
            lookup[(value, d)].append((key, split))
        exact = near = 0
        for key, (value, d, split) in a.items():
            for offset in range(-3, 4):
                for other, other_split in lookup.get((value, d + timedelta(days=offset)), []):
                    exact += int(offset == 0)
                    near += int(offset != 0)
                    flags.append(dict(source_a=left, context_a=key, split_a=split,
                                      source_b=right, context_b=other, split_b=other_split,
                                      amount=str(value), date_gap_days=abs(offset),
                                      reason='EQUAL_AMOUNT_DATE' if offset == 0 else 'EQUAL_AMOUNT_NEAR_DATE',
                                      review_status='PENDING_NOT_CONFIRMED_DUPLICATE'))
        comparisons.append(dict(source_a=left, source_b=right, contexts_a=len(a), contexts_b=len(c),
                                exact_amount_date_flags=exact, near_date_flags=near,
                                literal_context_id_overlap=len(set(a) & set(c)),
                                entity_identity_check='NOT_COMPARABLE',
                                invoice_identity_check='NOT_COMPARABLE',
                                semantic_duplicate_check='NOT_PERFORMED'))
    for name, expected in hashes.items():
        if digest(root / name) != expected:
            raise ValueError(f'Input changed during audit: {name}')
    out = root / 'assessment_reports/cross_source_leakage'
    out.mkdir(parents=True, exist_ok=True)
    files = {'cross_source_comparisons.csv': (comparisons, list(comparisons[0])),
             'cross_source_transaction_review.csv': (flags, ['source_a','context_a','split_a','source_b','context_b','split_b','amount','date_gap_days','reason','review_status'])}
    for name, (rows, fields) in files.items():
        with (out / name).open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    result = dict(scope='CROSS_SOURCE_AMOUNT_DATE_SCREENING_NOT_OFFICIAL',
                  source_context_counts={name:len(rows) for name,rows in sources.items()},
                  benchrec_unparseable_rows=bench_skipped, source_pairs=len(comparisons),
                  comparisons=comparisons, total_review_flags=len(flags),
                  date_window_days=3, amount_basis='ABSOLUTE_RECORDED_AMOUNT',
                  currency_comparability_verified=False, entity_identity_verified=False,
                  invoice_identity_verified=False, semantic_duplicate_audit_completed=False,
                  cross_source_leakage_verified=False, official_test_contexts=0,
                  g0='PENDING', g1='NOT_COMPLETED', input_sha256=hashes,
                  output_sha256={name:digest(out/name) for name in files})
    (out/'cross_source_leakage_summary.json').write_text(json.dumps(result,indent=4)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=4))


WORKFLOWS = {
    "audit_cross_source_leakage": run_audit_cross_source_leakage,
    "audit_moteml_partition_leakage": run_audit_moteml_partition_leakage,
    "prepare_moteml_source_split": run_prepare_moteml_source_split,
    'prepare_moteml_group_split': run_prepare_moteml_group_split,
    'prepare_group_split': run_prepare_group_split,
    'audit_benchrec_split_groups': run_audit_benchrec_split_groups,
    'prepare_benchrec_group_split': run_prepare_benchrec_group_split,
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
