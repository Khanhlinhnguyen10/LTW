"""Dataset validation workflows for ACC-AI-01.

Week 1: BenchRec and MoteML reference validation.
Week 2: MoteML payment history audit.

Historical references are not automatically verified labels.
"""

import sys
import re


def normalize_vendor(value: str) -> str:
    """Normalize vendor formatting without removing legal identifiers."""
    value = value.strip().upper()
    value = re.sub(r"\s+", " ", value)
    return re.sub(r"\s*&\s*", "&", value)


def run_validate_benchrec_labels():
    import argparse as _tv4_argparse
    from pathlib import Path as _tv4_Path

    _tv4_parser = _tv4_argparse.ArgumentParser(
        description="Bank reconciliation dataset preparation"
    )

    _tv4_parser.add_argument(
        "--data-root",
        required=True,
        type=_tv4_Path,
        help="Directory containing BenchRec and MoteML"
    )

    _tv4_args = _tv4_parser.parse_args()
    _tv4_data_root = _tv4_args.data_root.resolve()

    if not _tv4_data_root.is_dir():
        raise FileNotFoundError(_tv4_data_root)

    from pathlib import Path
    import pandas as pd

    DATA_DIR = Path(str(_tv4_data_root / 'BenchRec' / 'raw'))

    id_types = {
        "A_id": "string",
        "B_id": "string",
        "matchId": "string",
    }

    train = pd.read_csv(
        DATA_DIR / "BenchRec_cash_v1.0_train.csv",
        dtype=id_types,
        low_memory=False,
    )

    eval_df = pd.read_csv(
        DATA_DIR / "BenchRec_cash_v1.0_eval.csv",
        dtype=id_types,
        low_memory=False,
    )

    solution = pd.read_csv(
        DATA_DIR / "BenchRec_cash_v1.0_solution.csv",
        dtype={"B_id": "string"},
    )

    print("=" * 65)
    print("BENCHREC LABEL VALIDATION - ACC-AI-01")
    print("=" * 65)

    # 1. Tach giao dich A va B
    train_a = train[train["A_id"].notna()].copy()
    train_b = train[train["B_id"].notna()].copy()

    eval_a = eval_df[eval_df["A_id"].notna()].copy()
    eval_b = eval_df[eval_df["B_id"].notna()].copy()

    # 2. Kiem tra targetAllocation trong Train
    print("\nTRAIN LABEL STATISTICS")

    print("Tong giao dich B:", len(train_b))

    print(
        "B co targetAllocation:",
        train_b["targetAllocation"].notna().sum(),
    )

    print(
        "B thieu targetAllocation:",
        train_b["targetAllocation"].isna().sum(),
    )

    # 3. Kiem tra A_allocation
    print("\nA_ALLOCATION STATISTICS")

    for name, df in [("TRAIN", train_a), ("EVAL", eval_a)]:

        print("\nDATASET:", name)

        print("Tong giao dich A:", len(df))

        print(
            "Allocation duy nhat:",
            df["A_allocation"].nunique(),
        )

        print(
            "Allocation trung lap:",
            df["A_allocation"].dropna().duplicated().sum(),
        )

    # 4. Lien ket dap an Eval
    eval_labeled = eval_b.drop(
        columns=["targetAllocation"]
    ).merge(
        solution,
        on="B_id",
        how="left",
        validate="one_to_one",
    )

    print("\nEVAL LABEL JOIN")
    print("So dong sau khi join:", len(eval_labeled))

    # 5. Kiem tra allocation khop chinh xac
    for name, a_df, b_df in [
        ("TRAIN", train_a, train_b),
        ("EVAL", eval_a, eval_labeled),
    ]:

        allocation_counts = (
            a_df["A_allocation"]
            .dropna()
            .value_counts()
        )

        labeled = b_df[
            b_df["targetAllocation"].notna()
        ].copy()

        counts = (
            labeled["targetAllocation"]
            .map(allocation_counts)
            .fillna(0)
            .astype(int)
        )

        print("\nEXACT ALLOCATION CHECK:", name)

        print("B co nhan:", len(labeled))
        print("Khop dung 1 A:", (counts == 1).sum())
        print("Khop nhieu A:", (counts > 1).sum())
        print("Khong khop chinh xac:", (counts == 0).sum())

        unmatched = labeled.loc[
            counts == 0,
            ["B_id", "targetAllocation"],
        ]

        print("\n3 MAU KHONG KHOP CHINH XAC:")
        print(unmatched.head(3).to_string(index=False))

    print("\n" + "=" * 65)
    print("HOAN THANH KIEM TRA NHAN")
    print("=" * 65)


def run_validate_moteml_labels():
    import argparse as _tv4_argparse
    from pathlib import Path as _tv4_Path

    _tv4_parser = _tv4_argparse.ArgumentParser(
        description="Bank reconciliation dataset preparation"
    )

    _tv4_parser.add_argument(
        "--data-root",
        required=True,
        type=_tv4_Path,
        help="Directory containing BenchRec and MoteML"
    )

    _tv4_args = _tv4_parser.parse_args()
    _tv4_data_root = _tv4_args.data_root.resolve()

    if not _tv4_data_root.is_dir():
        raise FileNotFoundError(_tv4_data_root)

    from pathlib import Path
    from decimal import Decimal
    import pandas as pd

    DATA_DIR = Path(str(_tv4_data_root / 'MoteML' / 'raw'))

    REGIONS = ["baton-rouge", "urbana"]

    print("=" * 65)
    print("MOTEML LABEL VALIDATION - ACC-AI-01")
    print("=" * 65)

    for region in REGIONS:

        folder = DATA_DIR / region

        payments = pd.read_csv(
            folder / "payments.csv",
            dtype="string",
        )

        bank = pd.read_csv(
            folder / "payments_bank.csv",
            dtype="string",
        )

        invoices = pd.read_csv(
            folder / "open_invoices.csv",
            dtype="string",
        )

        answers = pd.read_csv(
            folder / "answer_key.csv",
            dtype="string",
        )

        print("\n" + "=" * 65)
        print("REGION:", region.upper())
        print("=" * 65)

        # 1. Kiem tra lien ket payment_id
        payment_ids = set(payments["payment_id"])
        bank_ids = set(bank["payment_id"])
        answer_ids = set(answers["payment_id"])

        print("\nPAYMENT ID CHECK")

        print("Tong payments:", len(payments))
        print("Tong bank payments:", len(bank))
        print("Tong answers:", len(answers))

        print(
            "Payment thieu bank:",
            len(payment_ids - bank_ids),
        )

        print(
            "Bank thieu answer:",
            len(bank_ids - answer_ids),
        )

        print(
            "Answer khong co bank:",
            len(answer_ids - bank_ids),
        )

        # 2. Kiem tra khoa hoa don
        print("\nINVOICE KEY CHECK")

        print(
            "Invoice ID trung:",
            invoices["invoice_id"].duplicated().sum(),
        )

        print(
            "Vendor + Invoice ID trung:",
            invoices.duplicated(
                subset=["vendor", "invoice_id"]
            ).sum(),
        )

        # 3. Phan tich nhom hoa don
        invoice_counts = answers["invoice_ids"].apply(
            lambda value: len(
                [x for x in value.split(";") if x.strip()]
            )
        )

        print("\nMATCH GROUP STATISTICS")

        print("1 hoa don:", (invoice_counts == 1).sum())
        print("2-5 hoa don:", invoice_counts.between(2, 5).sum())
        print("6+ hoa don:", (invoice_counts >= 6).sum())
        print("So hoa don lon nhat:", invoice_counts.max())

        # 4. Tao bang tra cuu
        invoice_lookup = {}

        for row in invoices.itertuples(index=False):

            key = (row.vendor, row.invoice_id)

            invoice_lookup.setdefault(key, []).append(row)

        payment_lookup = payments.set_index(
            "payment_id"
        ).to_dict("index")

        bank_lookup = bank.set_index(
            "payment_id"
        ).to_dict("index")

        # 5. Kiem tra ground truth
        missing_invoice = 0
        ambiguous_invoice = 0
        missing_payment = 0
        duplicate_answer_ids = 0
        amount_match = 0
        amount_mismatch = 0
        future_invoice = 0
        bank_amount_mismatch = 0

        for answer in answers.itertuples(index=False):

            payment = payment_lookup.get(answer.payment_id)
            bank_row = bank_lookup.get(answer.payment_id)

            if payment is None or bank_row is None:
                missing_payment += 1
                continue

            invoice_ids = [
                x.strip()
                for x in answer.invoice_ids.split(";")
                if x.strip()
            ]

            if len(invoice_ids) != len(set(invoice_ids)):
                duplicate_answer_ids += 1
                continue

            payment_amount = Decimal(payment["amount"])
            bank_amount = Decimal(bank_row["amount"])

            if payment_amount != -bank_amount:
                bank_amount_mismatch += 1

            total_amount = Decimal("0")
            has_missing = False
            has_ambiguous = False
            has_future = False

            for invoice_id in invoice_ids:

                key = (answer.vendor, invoice_id)
                matches = invoice_lookup.get(key, [])

                if len(matches) == 0:
                    has_missing = True
                    continue

                if len(matches) > 1:
                    has_ambiguous = True
                    continue

                invoice = matches[0]

                total_amount += Decimal(invoice.amount)

                if invoice.invoice_date > bank_row["date"]:
                    has_future = True

            if has_missing:
                missing_invoice += 1

            if has_ambiguous:
                ambiguous_invoice += 1

            if has_future:
                future_invoice += 1

            if has_missing or has_ambiguous:
                continue

            if total_amount == payment_amount:
                amount_match += 1
            else:
                amount_mismatch += 1

        print("\nGROUND TRUTH VALIDATION")

        print("Thieu payment/bank:", missing_payment)
        print("Nhom co invoice ID lap:", duplicate_answer_ids)
        print("Nhom thieu hoa don:", missing_invoice)
        print("Nhom co hoa don mo ho:", ambiguous_invoice)
        print("Nhom khop tong tien:", amount_match)
        print("Nhom lech tong tien:", amount_mismatch)
        print("Nhom co hoa don sau cutoff:", future_invoice)
        print("Bank lech so tien goc:", bank_amount_mismatch)

    print("\n" + "=" * 65)
    print("HOAN THANH KIEM TRA NHAN MOTEML")
    print("=" * 65)


# =========================================================
# WEEK 2 - MOTEML PAYMENT HISTORY AUDIT
# =========================================================

def run_audit_moteml_history():
    """Audit historical invoice references without verifying labels."""

    import argparse
    import json
    from pathlib import Path
    from collections import Counter
    from decimal import Decimal, InvalidOperation

    import pandas as pd

    parser = argparse.ArgumentParser(
        description="Audit MoteML payment history"
    )

    parser.add_argument(
        "--data-root",
        required=True,
        type=Path,
        help="Directory containing BenchRec and MoteML",
    )

    args = parser.parse_args()
    raw_dir = args.data_root.resolve() / "MoteML" / "raw"

    if not raw_dir.is_dir():
        raise FileNotFoundError(raw_dir)

    results = {
        "task_id": "ACC-AI-01",
        "flow_id": "ACC-MF-06",
        "source": "MoteML",
        "scope": "WEEK_2_PAYMENT_HISTORY_AUDIT",
        "status": "DRAFT_PENDING_G0",
        "regions": {},
        "open_balance_verified": False,
        "official_cutoff_verified": False,
        "verified_labels_generated": 0,
    }

    def read_csv(path, required_columns):
        frame = pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False,
        )

        missing = set(required_columns) - set(frame.columns)

        if missing:
            raise ValueError(
                f"{path.name}: missing columns {sorted(missing)}"
            )

        return frame

    def parse_amount(value):
        amount = Decimal(value)

        if not amount.is_finite():
            raise ValueError("Non-finite amount")

        return amount

    for region in ("baton-rouge", "urbana"):

        folder = raw_dir / region

        payments = read_csv(
            folder / "payments.csv",
            ["payment_id", "date", "amount", "payee"],
        )

        bank = read_csv(
            folder / "payments_bank.csv",
            ["payment_id", "date", "amount", "payee"],
        )

        invoices = read_csv(
            folder / "open_invoices.csv",
            ["invoice_id", "invoice_date", "amount", "vendor"],
        )

        answers = read_csv(
            folder / "answer_key.csv",
            ["payment_id", "vendor", "invoice_ids"],
        )

        counts = Counter({
            "payments": len(payments),
            "bank_transactions": len(bank),
            "invoices": len(invoices),
            "answers": len(answers),
            "invalid_reference_groups": 0,
            "missing_payment_or_bank": 0,
            "missing_or_ambiguous_invoice": 0,
            "invalid_dates": 0,
            "invalid_amounts": 0,
            "resolved_groups": 0,
            "exact_amount_groups": 0,
            "amount_mismatch_groups": 0,
            "bank_amount_mismatch": 0,
            "invoice_after_payment": 0,
            "invoice_after_bank_date": 0,
        })

        invoice_usage = Counter()
        invoice_lookup = {}

        # 1. Validate payment keys
        for name, frame in (
            ("payments", payments),
            ("bank", bank),
            ("answers", answers),
        ):
            counts[f"{name}_duplicate_ids"] = int(
                frame["payment_id"].duplicated().sum()
            )

            counts[f"{name}_empty_ids"] = int(
                frame["payment_id"].str.strip().eq("").sum()
            )

            if (
                counts[f"{name}_empty_ids"] > 0
                or counts[f"{name}_duplicate_ids"] > 0
            ):
                raise ValueError(
                    f"{region}: invalid {name} payment IDs"
                )

        payment_ids = set(payments["payment_id"])
        bank_ids = set(bank["payment_id"])
        answer_ids = set(answers["payment_id"])

        counts["payments_without_bank"] = len(
            payment_ids - bank_ids
        )

        counts["bank_without_answer"] = len(
            bank_ids - answer_ids
        )

        counts["answers_without_payment"] = len(
            answer_ids - payment_ids
        )

        # 2. Build invoice lookup by vendor and invoice ID
        counts["duplicate_invoice_keys"] = int(
            invoices.duplicated(
                subset=["vendor", "invoice_id"]
            ).sum()
        )

        normalized_keys = invoices.assign(
            vendor_normalized=invoices["vendor"].map(normalize_vendor)
        )
        counts["duplicate_normalized_invoice_keys"] = int(
            normalized_keys.duplicated(
                subset=["vendor_normalized", "invoice_id"],
                keep=False,
            ).sum()
        )
        counts["normalized_reference_groups"] = 0

        for row in invoices.itertuples(index=False):
            key = (normalize_vendor(row.vendor), row.invoice_id)
            invoice_lookup.setdefault(key, []).append(row)

        payment_lookup = payments.set_index(
            "payment_id"
        ).to_dict("index")

        bank_lookup = bank.set_index(
            "payment_id"
        ).to_dict("index")

        # 3. Audit historical reference groups
        for answer in answers.itertuples(index=False):

            ids = [
                value.strip()
                for value in answer.invoice_ids.split(";")
                if value.strip()
            ]

            if (
                not answer.vendor.strip()
                or not ids
                or len(ids) != len(set(ids))
            ):
                counts["invalid_reference_groups"] += 1
                continue

            keys = [
                (normalize_vendor(answer.vendor), invoice_id)
                for invoice_id in ids
            ]

            # Count historical references, not confirmed allocations.
            invoice_usage.update(keys)

            payment = payment_lookup.get(answer.payment_id)
            bank_row = bank_lookup.get(answer.payment_id)

            if payment is None or bank_row is None:
                counts["missing_payment_or_bank"] += 1
                continue

            if any(
                len(invoice_lookup.get(key, [])) != 1
                for key in keys
            ):
                counts["missing_or_ambiguous_invoice"] += 1
                continue

            members = [
                invoice_lookup[key][0]
                for key in keys
            ]

            if any(member.vendor != answer.vendor for member in members):
                counts["normalized_reference_groups"] += 1

            # 4. Validate dates
            payment_date = pd.to_datetime(
                payment["date"],
                errors="coerce",
            )

            bank_date = pd.to_datetime(
                bank_row["date"],
                errors="coerce",
            )

            invoice_dates = [
                pd.to_datetime(
                    member.invoice_date,
                    errors="coerce",
                )
                for member in members
            ]

            if (
                pd.isna(payment_date)
                or pd.isna(bank_date)
                or any(pd.isna(d) for d in invoice_dates)
            ):
                counts["invalid_dates"] += 1
                continue

            # 5. Validate amounts using Decimal
            try:
                total = sum(
                    (
                        parse_amount(member.amount)
                        for member in members
                    ),
                    Decimal("0"),
                )

                payment_amount = parse_amount(
                    payment["amount"]
                )

                bank_amount = parse_amount(
                    bank_row["amount"]
                )

            except (InvalidOperation, ValueError):
                counts["invalid_amounts"] += 1
                continue

            counts["resolved_groups"] += 1

            if total == payment_amount:
                counts["exact_amount_groups"] += 1
            else:
                counts["amount_mismatch_groups"] += 1

            if payment_amount != -bank_amount:
                counts["bank_amount_mismatch"] += 1

            if any(
                d > payment_date for d in invoice_dates
            ):
                counts["invoice_after_payment"] += 1

            if any(
                d > bank_date for d in invoice_dates
            ):
                counts["invoice_after_bank_date"] += 1

        # 6. Detect invoice reuse across historical payments
        counts["distinct_referenced_invoice_keys"] = len(
            invoice_usage
        )

        counts["reused_invoice_keys"] = sum(
            count > 1
            for count in invoice_usage.values()
        )

        counts["maximum_invoice_reuse"] = max(
            invoice_usage.values(),
            default=0,
        )

        # 7. Verify audit accounting consistency
        classified_groups = sum(
            counts[key]
            for key in (
                "invalid_reference_groups",
                "missing_payment_or_bank",
                "missing_or_ambiguous_invoice",
                "invalid_dates",
                "invalid_amounts",
                "resolved_groups",
            )
        )

        if classified_groups != len(answers):
            raise RuntimeError(
                f"{region}: inconsistent audit group count"
            )

        if (
            counts["exact_amount_groups"]
            + counts["amount_mismatch_groups"]
            != counts["resolved_groups"]
        ):
            raise RuntimeError(
                f"{region}: inconsistent amount audit count"
            )

        counts["audit_consistency_passed"] = True

        results["regions"][region] = dict(counts)

    # 8. Export audit evidence outside the repository
    report_path = (
        args.data_root.resolve()
        / "MoteML"
        / "reports"
        / "payment_history_audit.json"
    )

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path.write_text(
        json.dumps(
            results,
            indent=4,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    print("=" * 65)
    print("MOTEML PAYMENT HISTORY AUDIT - ACC-AI-01")
    print("=" * 65)

    print(
        json.dumps(
            results,
            indent=4,
            ensure_ascii=False,
        )
    )

    print(f"\nReport saved: {report_path}")


# =========================================================
# WORKFLOW REGISTRY
# =========================================================

WORKFLOWS = {
    'validate_benchrec_labels': run_validate_benchrec_labels,
    'validate_moteml_labels': run_validate_moteml_labels,
    'audit_moteml_history': run_audit_moteml_history,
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
