"""Dataset validation workflows for ACC-AI-01.

Week 1: BenchRec and MoteML reference validation.
Week 2: MoteML payment history audit and train review evidence.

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
# G1 - SOURCE EVIDENCE FOR TRAIN REVIEW
# =========================================================

def collect_moteml_review_evidence(root, queue_path=None, queue=None):
    """Read raw source and compare candidates without assigning labels."""
    import csv
    import hashlib
    import json
    from collections import Counter
    from datetime import date
    from decimal import Decimal

    partition = root / 'splits' / 'week2_source_partition'
    hashes = {}

    def read(path, columns):
        hashes[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle)
            if not set(columns).issubset(reader.fieldnames or []):
                raise ValueError(f'Missing columns: {path}')
            return list(reader)

    def unique(rows, key):
        result = {}
        for row in rows:
            value = key(row)
            if value in result or not value:
                raise ValueError(f'Duplicate or empty key: {value}')
            result[value] = row
        return result

    def money(value):
        result = Decimal(value)
        if not result.is_finite():
            raise ValueError('Non-finite amount')
        return result

    def day(value):
        return date.fromisoformat(value)

    if queue is None:
        queue = read(queue_path, ['source', 'region', 'context_id', 'candidate_id',
            'ledger_ids', 'ledger_count', 'bank_amount', 'ledger_total', 'amount_difference',
            'split', 'review_status', 'relevance_label', 'is_hard_negative'])
    assignments = unique(read(partition / 'context_assignments.csv', ['context_id', 'split']),
                         lambda r: tuple(json.loads(r['context_id'])))
    ledger_assignments = unique(read(partition / 'ledger_assignments.csv', ['ledger_id', 'split']),
                                lambda r: tuple(json.loads(r['ledger_id'])))
    unique(queue, lambda r: r['candidate_id'])
    sources = {}
    for region in ('baton-rouge', 'urbana'):
        folder = root / 'raw' / region
        payments = unique(read(folder / 'payments.csv', ['payment_id','date','amount','payee']), lambda r: r['payment_id'])
        bank = unique(read(folder / 'payments_bank.csv', ['payment_id','date','amount','payee']), lambda r: r['payment_id'])
        answers = unique(read(folder / 'answer_key.csv', ['payment_id','vendor','invoice_ids']), lambda r: r['payment_id'])
        invoices = unique(read(folder / 'open_invoices.csv', ['vendor','invoice_id','invoice_date','amount']),
                          lambda r: (normalize_vendor(r['vendor']), r['invoice_id']))
        if set(payments) != set(bank) or set(bank) != set(answers):
            raise ValueError(f'{region}: inconsistent payment keys')
        usage = Counter((normalize_vendor(a['vendor']), i.strip()) for a in answers.values()
                        for i in a['invoice_ids'].split(';') if i.strip())
        sources[region] = payments, bank, answers, invoices, usage

    evidence = []
    counts = Counter()
    contexts = set()
    for row in queue:
        context = tuple(json.loads(row['context_id']))
        region = row['region']
        if (len(context) != 3 or context[:2] != ('MoteML', region) or row['source'] != 'MoteML'
                or row['split'] != 'draft_train' or assignments[context]['split'] != 'draft_train'
                or row['review_status'] != 'PENDING' or row['relevance_label'] or row['is_hard_negative']):
            raise ValueError('Unexpected review context or state')
        contexts.add(context)
        payments, bank, answers, invoices, usage = sources[region]
        payment, statement, answer = (table[context[2]] for table in (payments, bank, answers))
        ids = [i.strip() for i in answer['invoice_ids'].split(';') if i.strip()]
        reference = {(normalize_vendor(answer['vendor']), i) for i in ids}
        if not ids or len(reference) != len(ids):
            raise ValueError('Invalid reference group')
        members = [invoices[k] for k in reference]
        ref_total = sum((money(m['amount']) for m in members), Decimal(0))
        bank_amount = money(statement['amount'])
        payment_amount = money(payment['amount'])
        bank_date = day(statement['date'])
        payment_date = day(payment['date'])
        reference_consistent = (ref_total == payment_amount == -bank_amount
            and all(day(m['invoice_date']) <= min(bank_date, payment_date) for m in members)
            and all(usage[k] == 1 for k in reference))
        ledger_ids = [tuple(json.loads(i)) for i in json.loads(row['ledger_ids'])]
        if not ledger_ids or len(ledger_ids) != len(set(ledger_ids)) or len(ledger_ids) != int(row['ledger_count']):
            raise ValueError('Invalid candidate members')
        keys = set()
        candidate_members = []
        for ledger in ledger_ids:
            if len(ledger) != 4 or ledger[:2] != ('MoteML', region) or ledger_assignments[ledger]['split'] != 'draft_train':
                raise ValueError('Candidate crosses source partition')
            key = (normalize_vendor(ledger[2]), ledger[3])
            keys.add(key)
            candidate_members.append(invoices[key])
        if len(keys) != len(ledger_ids):
            raise ValueError('Duplicate normalized candidate members')
        total = sum((money(m['amount']) for m in candidate_members), Decimal(0))
        gap = abs(abs(bank_amount) - total)
        if bank_amount != money(row['bank_amount']) or total != money(row['ledger_total']) or gap != money(row['amount_difference']):
            raise ValueError('Candidate amounts differ from raw evidence')
        before_date = all(day(m['invoice_date']) <= bank_date for m in candidate_members)
        if not reference_consistent or not before_date:
            status = 'UNKNOWN_SOURCE_CONDITION'
        elif keys == reference:
            status = 'EXACT_HISTORICAL_REFERENCE'
        elif keys & reference:
            status = 'PARTIAL_HISTORICAL_REFERENCE'
        else:
            status = 'DISJOINT_HISTORICAL_REFERENCE'
        counts[status] += 1
        evidence.append({'context_id': row['context_id'], 'candidate_id': row['candidate_id'],
            'split': row['split'], 'region': region, 'benchmark_evidence_status': status,
            'reference_consistent': reference_consistent, 'reference_ledger_count': len(reference),
            'reference_overlap_count': len(keys & reference), 'reference_total': str(ref_total),
            'candidate_total': str(total), 'amount_difference': str(gap),
            'candidate_vendor_matches_reference': all(k[0] == normalize_vendor(answer['vendor']) for k in keys),
            'invoice_dates_not_after_bank_date': before_date,
            'currency_verified': False, 'open_balance_verified': False, 'official_cutoff_verified': False,
            'relevance_label': '', 'is_hard_negative': '', 'review_status': 'PENDING',
            'review_note': 'Historical comparison only; business eligibility and independent review pending.'})
    return evidence, counts, contexts, hashes


def run_audit_moteml_review_evidence():
    """Compare review candidates with raw benchmark evidence, not business labels."""
    import argparse
    import csv
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', required=True, type=Path)
    args = parser.parse_args()
    root = args.data_root.resolve() / 'MoteML'
    partition = root / 'splits' / 'week2_source_partition'
    queue_path = partition / 'review_preparation' / 'train_review_queue.csv'
    output = partition / 'review_evidence'
    if output.exists():
        raise FileExistsError(f'Preserve existing evidence before rerun: {output}')
    evidence, counts, contexts, hashes = collect_moteml_review_evidence(root, queue_path=queue_path)
    if len(evidence) != 5000:
        raise ValueError('Expected 5000 unique review candidates')
    summary = {'scope': 'TRAIN_REVIEW_SOURCE_EVIDENCE_NOT_OFFICIAL', 'review_pairs': len(evidence),
        'review_contexts': len(contexts), 'evidence_distribution': dict(counts),
        'verified_labels_generated': 0, 'official_test_contexts': 0,
        'currency_verified': False, 'open_balance_verified': False, 'official_cutoff_verified': False,
        'independent_review_completed': False, 'input_sha256': hashes}
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'train_source_evidence.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(evidence[0]))
        writer.writeheader()
        writer.writerows(evidence)
    (output / 'source_evidence_summary.json').write_text(json.dumps(summary, indent=4) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=4))


# =========================================================
# G1 - AMBIGUITY SCREENING AND REVIEW QUEUE SUPPLEMENT
# =========================================================

def run_prepare_moteml_ambiguity_review():
    """Retain ambiguous pairs separately and supplement the train review queue."""
    import argparse
    import csv
    import hashlib
    import json
    import random
    import unicodedata
    from collections import Counter
    from decimal import Decimal
    from pathlib import Path
    from tempfile import TemporaryDirectory

    parser = argparse.ArgumentParser(description=run_prepare_moteml_ambiguity_review.__doc__)
    parser.add_argument('--data-root', required=True, type=Path)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    root = args.data_root.resolve() / 'MoteML'
    partition = root / 'splits' / 'week2_source_partition'
    prepared = partition / 'review_preparation'
    source_evidence = partition / 'review_evidence'
    candidates = partition / 'candidates'
    output = partition / 'ambiguity_review'
    if output.exists():
        raise FileExistsError(f'Preserve existing review work: {output}')
    hashes = {}

    def digest(path):
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        hashes[path.relative_to(root).as_posix()] = value
        return value

    def read(path, required):
        digest(path)
        with path.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle)
            fields = reader.fieldnames or []
            if not set(required) <= set(fields) or len(fields) != len(set(fields)):
                raise ValueError(f'Invalid CSV columns: {path}')
            return list(reader), fields

    def read_json(path):
        digest(path)
        return json.loads(path.read_text(encoding='utf-8-sig'))

    def indexed(rows, key):
        result = {}
        for row in rows:
            value = row[key]
            if not value or value in result:
                raise ValueError(f'Duplicate or empty {key}: {value}')
            result[value] = row
        return result

    def verify(path, expected):
        if digest(path) != expected:
            raise ValueError(f'Checksum mismatch: {path}')

    def write_csv(path, rows, fields):
        with path.open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def alias(value):
        # Screening only: punctuation and common legal suffixes do not prove identity.
        words = re.sub(r'[^\w]+', ' ', unicodedata.normalize('NFKC', value).casefold()).split()
        while len(words) > 1 and words[-1] in {'llc', 'inc', 'corp', 'corporation', 'ltd', 'limited', 'co', 'company'}:
            words.pop()
        return ' '.join(words)

    queue_path = prepared / 'train_review_queue.csv'
    key_path = prepared / 'train_selection_key.csv'
    evidence_path = source_evidence / 'train_source_evidence.csv'
    pool_path = candidates / 'draft_candidate_pool.csv'
    label_path = candidates / 'draft_candidate_label_audit.csv'
    prep = read_json(prepared / 'review_preparation_summary.json')
    previous = read_json(source_evidence / 'source_evidence_summary.json')
    for name, path in ((queue_path.name, queue_path), (key_path.name, key_path)):
        verify(path, prep['output_sha256'][name])
    for path in (pool_path, label_path):
        verify(path, prep['input_sha256'][path.name])
    # The earlier report may use Windows path separators.
    for name, expected in previous['input_sha256'].items():
        path = (root / name.replace(chr(92), '/')).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Invalid evidence input path')
        verify(path, expected)

    queue, queue_fields = read(queue_path, ['candidate_id', 'context_id', 'split', 'review_status', 'ledger_ids'])
    selection, key_fields = read(key_path, ['candidate_id', 'context_id', 'draft_label_status'])
    stored, evidence_fields = read(evidence_path, ['candidate_id', 'context_id', 'benchmark_evidence_status',
        'candidate_vendor_matches_reference', 'amount_difference'])
    pool, pool_fields = read(pool_path, ['candidate_id', 'context_id', 'split', 'ledger_ids'])
    labels, _ = read(label_path, ['candidate_id', 'context_id', 'split', 'draft_label_status', 'relevance_label', 'is_hard_negative'])
    qmap, smap, emap, pmap, lmap = (indexed(rows, 'candidate_id') for rows in (queue, selection, stored, pool, labels))
    if len(qmap) != 5000 or set(qmap) != set(smap) or set(qmap) != set(emap) or set(pmap) != set(lmap):
        raise ValueError('Review queue or candidate/label ID mismatch')
    if not set(qmap) <= set(pmap) or not set(pool_fields) <= set(queue_fields):
        raise ValueError('Queue does not match candidate pool schema')
    review_fields = [name for name in queue_fields if name not in pool_fields]
    for cid, row in qmap.items():
        if row['split'] != 'draft_train' or row['review_status'] != 'PENDING' or any(row[name] for name in review_fields if name != 'review_status'):
            raise ValueError('Existing review work must not be replaced')
        if any(row[name] != pmap[cid][name] for name in pool_fields):
            # Numeric CSV formatting can differ; require equality of all nonnumeric fields.
            numeric = {'ledger_count', 'bank_amount', 'ledger_total', 'amount_difference', 'relative_amount_difference', 'date_difference_days', 'vendor_similarity', 'heuristic_rank'}
            for name in pool_fields:
                a, b = row[name], pmap[cid][name]
                if a != b and (name not in numeric or Decimal(a) != Decimal(b)):
                    raise ValueError(f'Queue/pool mismatch: {cid} {name}')
        if any(x['context_id'] != row['context_id'] for x in (smap[cid], emap[cid], lmap[cid])) or smap[cid]['draft_label_status'] != lmap[cid]['draft_label_status']:
            raise ValueError('Review selection mismatch')
    for cid, row in pmap.items():
        label = lmap[cid]
        if row['context_id'] != label['context_id'] or row['split'] != label['split'] or label['relevance_label'] or label['is_hard_negative']:
            raise ValueError('Invalid draft candidate label')

    # Recompute the original evidence rather than trusting edited CSV flags.
    fresh, _, _, raw_hashes = collect_moteml_review_evidence(root, queue=queue)
    for row in fresh:
        old = emap[row['candidate_id']]
        if any(old.get(name) != str(value) for name, value in row.items()):
            raise ValueError(f'Source evidence changed: {row["candidate_id"]}')
    held = [row for row in fresh if row['benchmark_evidence_status'] == 'DISJOINT_HISTORICAL_REFERENCE'
            and row['candidate_vendor_matches_reference'] and Decimal(row['amount_difference']) == 0]
    held_ids = {row['candidate_id'] for row in held}
    positive = 'HISTORICAL_POSITIVE_CANDIDATE'
    hard = 'HARD_NEGATIVE_REVIEW_CANDIDATE'
    ordinary = 'NEGATIVE_REVIEW_CANDIDATE'
    allowed = {positive, hard, ordinary}
    if any(row['draft_label_status'] not in allowed for row in selection):
        raise ValueError('Unexpected selection category')
    for row in fresh:
        status = smap[row['candidate_id']]['draft_label_status']
        expected = 'EXACT_HISTORICAL_REFERENCE' if status == positive else 'DISJOINT_HISTORICAL_REFERENCE'
        if row['benchmark_evidence_status'] != expected:
            raise ValueError('Draft selection inconsistent with raw benchmark')
    retained = [row for row in queue if row['candidate_id'] not in held_ids]
    positive_contexts = {row['context_id'] for row in retained if smap[row['candidate_id']]['draft_label_status'] == positive}
    # Select only ordinary negatives from already represented positive train contexts.
    # This preserves the remaining hard-negative examples without optimizing on test.
    answer_vendors = {}
    for region in ('baton-rouge', 'urbana'):
        answers, _ = read(root / 'raw' / region / 'answer_key.csv', ['payment_id', 'vendor'])
        for row in answers:
            answer_vendors[('MoteML', region, row['payment_id'])] = alias(row['vendor'])
    eligible = []
    for cid, row in pmap.items():
        if (cid in qmap or row['split'] != 'draft_train' or row['context_id'] not in positive_contexts
                or lmap[cid]['draft_label_status'] != ordinary):
            continue
        context = tuple(json.loads(row['context_id']))
        vendor = answer_vendors[context]
        ledger_ids = [json.loads(value) for value in json.loads(row['ledger_ids'])]
        if not vendor or not ledger_ids or any(not alias(item[2]) or alias(item[2]) == vendor for item in ledger_ids):
            continue
        if Decimal(row['amount_difference']) <= 0:
            continue
        eligible.append(row)
    eligible.sort(key=lambda row: row['candidate_id'])
    random.Random(args.seed).shuffle(eligible)
    if len(eligible) < len(held):
        raise ValueError('Insufficient ordinary replacement candidates; do not use validation/test')
    replacements = []
    replacement_evidence = []
    # Recheck selected replacements against raw source, not merely the draft status.
    if held:
        checked_rows = []
        for row in eligible[:len(held)]:
            candidate = dict(row)
            candidate.update({name: '' for name in review_fields})
            candidate['review_status'] = 'PENDING'
            checked_rows.append(candidate)
        replacement_evidence, _, _, _ = collect_moteml_review_evidence(root, queue=checked_rows)
        for row in replacement_evidence:
            if (row['benchmark_evidence_status'] != 'DISJOINT_HISTORICAL_REFERENCE' or row['candidate_vendor_matches_reference']
                    or Decimal(row['amount_difference']) <= 0):
                raise ValueError('Replacement evidence not sufficiently clear for review')
        replacements = checked_rows
    revised = sorted(retained + replacements, key=lambda row: (row['context_id'], row['candidate_id']))
    revised_ids = {row['candidate_id'] for row in revised}
    if len(revised) != 5000 or len(revised_ids) != 5000 or revised_ids & held_ids:
        raise ValueError('Revised review queue count mismatch')
    revised_key = [{name: lmap[row['candidate_id']][name] for name in key_fields} for row in revised]
    distribution = Counter(row['draft_label_status'] for row in revised_key)
    negatives = distribution[ordinary] + distribution[hard]
    ratio = 100 * distribution[hard] / negatives if negatives else 0
    if ratio < 30:
        raise ValueError('Proposed hard negative ratio below 30%; review selection policy')
    revised_evidence = sorted([row for row in fresh if row['candidate_id'] not in held_ids] + replacement_evidence,
                              key=lambda row: (row['context_id'], row['candidate_id']))
    if {row['candidate_id'] for row in revised_evidence} != revised_ids:
        raise ValueError('Revised evidence mismatch')
    # Held rows remain available for adjudication; they are not deleted or counted as negatives.
    held_rows = [dict(qmap[row['candidate_id']], ambiguity_status='UNKNOWN_PENDING_REVIEW',
                      ambiguity_reason='DISJOINT_SAME_VENDOR_EXACT_AMOUNT') for row in held]
    for name, value in raw_hashes.items():
        hashes[name.replace(chr(92), '/')] = value
    summary = {'scope': 'TRAIN_AMBIGUITY_SCREENING_NOT_OFFICIAL', 'seed': args.seed,
        'original_pairs': len(queue), 'held_unknown_pairs': len(held),
        'held_distribution': dict(Counter(smap[cid]['draft_label_status'] for cid in held_ids)),
        'eligible_ordinary_replacements': len(eligible), 'replacement_pairs': len(replacements),
        'revised_review_pairs': len(revised), 'revised_review_contexts': len({row['context_id'] for row in revised}),
        'revised_selection_distribution': dict(distribution), 'proposed_hard_negative_percent': round(ratio, 4),
        'same_vendor_different_amount_still_requires_review': sum(row['benchmark_evidence_status'] == 'DISJOINT_HISTORICAL_REFERENCE'
            and row['candidate_vendor_matches_reference'] and Decimal(row['amount_difference']) != 0 for row in revised_evidence),
        'replacement_policy': 'Ordinary draft negatives; existing positive train contexts; different conservative vendor alias; nonzero amount gap; raw source recheck',
        'validation_test_resampled': False, 'original_queue_preserved': True,
        'verified_labels_generated': 0, 'official_hard_negative_percent': None, 'official_test_contexts': 0,
        'independent_review_completed': False, 'currency_verified': False, 'open_balance_verified': False,
        'official_cutoff_verified': False, 'official_floor_verified': False, 'input_sha256': hashes}
    # Publish the new evidence folder only after all checks and writes succeed.
    with TemporaryDirectory(dir=partition, prefix='ambiguity_tmp_') as tmp:
        stage = Path(tmp) / 'results'
        stage.mkdir()
        write_csv(stage / 'train_review_queue.csv', revised, queue_fields)
        write_csv(stage / 'train_selection_key.csv', revised_key, key_fields)
        write_csv(stage / 'train_source_evidence.csv', revised_evidence, evidence_fields)
        write_csv(stage / 'held_ambiguity_queue.csv', held_rows, queue_fields + ['ambiguity_status', 'ambiguity_reason'])
        summary['output_sha256'] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(stage.iterdir())}
        (stage / 'ambiguity_review_summary.json').write_text(json.dumps(summary, indent=4) + '\n', encoding='utf-8')
        if output.exists():
            raise FileExistsError(output)
        stage.rename(output)
    print(json.dumps(summary, indent=4))
    print(f'Output: {output}')


# =========================================================
# G1 - INDEPENDENT HUMAN REVIEW (BENCHMARK SCOPE ONLY)
# =========================================================

def review_csv(path):
    import csv
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if not fields or len(fields) != len(set(fields)):
            raise ValueError(f'Invalid header: {path}')
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError(f'Malformed CSV: {path}')
        return rows


def review_index(rows, field='candidate_id'):
    result = {}
    for row in rows:
        key = row[field]
        if not key or key in result:
            raise ValueError(f'Duplicate or empty {field}: {key}')
        result[key] = row
    return result


def review_digest(path):
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review_write(path, rows, fields):
    import csv
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def review_inputs(root):
    import json
    folder = root / 'splits/week2_source_partition/ambiguity_review'
    summary = json.loads((folder / 'ambiguity_review_summary.json').read_text(encoding='utf-8-sig'))
    for name, expected in summary['input_sha256'].items():
        path = (root / name.replace(chr(92), '/')).resolve()
        if not path.is_relative_to(root) or review_digest(path) != expected:
            raise ValueError(f'Input checksum mismatch: {name}')
    for name in ('train_review_queue.csv', 'train_selection_key.csv', 'train_source_evidence.csv', 'held_ambiguity_queue.csv'):
        if review_digest(folder / name) != summary['output_sha256'][name]:
            raise ValueError(f'Ambiguity output checksum mismatch: {name}')
    queue = review_index(review_csv(folder / 'train_review_queue.csv'))
    if len(queue) != 5000 or any(r['split'] != 'draft_train' or r['review_status'] != 'PENDING' for r in queue.values()):
        raise ValueError('Expected 5000 pending train pairs')
    evidence, _, _, _ = collect_moteml_review_evidence(root, queue=list(queue.values()))
    stored = review_index(review_csv(folder / 'train_source_evidence.csv'))
    if set(stored) != set(queue) or any(stored[r['candidate_id']].get(k) != str(v) for r in evidence for k, v in r.items()):
        raise ValueError('Recomputed evidence mismatch')
    return folder, queue


def run_prepare_moteml_independent_review():
    """Export blind review templates; no human labels are generated."""
    import argparse
    import json
    import random
    from pathlib import Path
    from tempfile import TemporaryDirectory

    parser = argparse.ArgumentParser(description=run_prepare_moteml_independent_review.__doc__)
    parser.add_argument('--data-root', required=True, type=Path)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    root = args.data_root.resolve() / 'MoteML'
    folder, queue = review_inputs(root)
    output = folder.parent / 'independent_review'
    if output.exists():
        raise FileExistsError(output)
    # Treat every pair as potentially subjective. Uniform sampling avoids selecting
    # only easy cases; additional difficult cases may be reviewed separately.
    ids = sorted(queue)
    rng = random.Random(args.seed)
    double_ids = sorted(rng.sample(ids, (len(ids) + 4) // 5))
    bank = {}
    invoices = {}
    for region in ('baton-rouge', 'urbana'):
        raw = root / 'raw' / region
        for row in review_index(review_csv(raw / 'payments_bank.csv'), 'payment_id').values():
            bank[(region, row['payment_id'])] = row
        for row in review_csv(raw / 'open_invoices.csv'):
            key = (region, normalize_vendor(row['vendor']), row['invoice_id'])
            if key in invoices:
                raise ValueError('Duplicate normalized invoice')
            invoices[key] = row
    fields = ['candidate_id', 'context_id', 'region', 'bank_date', 'bank_description', 'bank_amount',
              'invoice_details', 'currency_match', 'open_balance_status', 'cutoff_status',
              'reviewer_id', 'relevance_label', 'is_hard_negative', 'review_note']
    def form(cid):
        row = queue[cid]
        context = json.loads(row['context_id'])
        statement = bank[(row['region'], context[2])]
        members = []
        for encoded in json.loads(row['ledger_ids']):
            ledger = json.loads(encoded)
            invoice = invoices[(ledger[1], normalize_vendor(ledger[2]), ledger[3])]
            members.append({k: invoice[k] for k in ('invoice_id', 'vendor', 'invoice_date', 'amount')})
        return dict(candidate_id=cid, context_id=row['context_id'], region=row['region'],
                    bank_date=statement['date'], bank_description=statement['payee'], bank_amount=row['bank_amount'],
                    invoice_details=json.dumps(members, ensure_ascii=False), currency_match=row['currency_match'],
                    open_balance_status=row['open_balance_status'], cutoff_status=row['cutoff_status'],
                    reviewer_id='', relevance_label='', is_hard_negative='', review_note='')
    primary_ids = ids[:]
    rng.shuffle(primary_ids)
    secondary_ids = double_ids[:]
    rng.shuffle(secondary_ids)
    with TemporaryDirectory(dir=folder.parent, prefix='review_tmp_') as tmp:
        stage = Path(tmp) / 'results'
        stage.mkdir()
        review_write(stage / 'reviewer1_template.csv', [form(cid) for cid in primary_ids], fields)
        review_write(stage / 'reviewer2_template.csv', [form(cid) for cid in secondary_ids], fields)
        review_write(stage / 'double_review_ids.csv', [{'candidate_id': cid} for cid in double_ids], ['candidate_id'])
        # Separate adjudicator form; only disagreements require a completed row.
        review_write(stage / 'adjudication_template.csv', [dict(candidate_id=cid, adjudicator_id='', relevance_label='', is_hard_negative='', adjudication_note='') for cid in double_ids],
                     ['candidate_id', 'adjudicator_id', 'relevance_label', 'is_hard_negative', 'adjudication_note'])
        summary = dict(scope='BLIND_REVIEW_PREPARATION_NOT_OFFICIAL', seed=args.seed,
                       primary_pairs=len(ids), double_review_pairs=len(double_ids), double_review_percent=20.0,
                       subjective_scope='All 5000 pairs conservatively treated as potentially subjective',
                       actual_reviews=0, agreement=None, verified_labels_generated=0,
                       input_summary_sha256=review_digest(folder / 'ambiguity_review_summary.json'),
                       output_sha256={p.name: review_digest(p) for p in stage.iterdir()})
        (stage / 'review_plan.json').write_text(json.dumps(summary, indent=4)+'\n', encoding='utf-8')
        stage.rename(output)
    print(json.dumps(summary, indent=4))
    print(f'Output: {output}')


def run_audit_moteml_review_results():
    """Audit actual reviewer submissions; agreement does not establish G1 approval."""
    import argparse
    import json
    from collections import Counter
    from pathlib import Path

    parser = argparse.ArgumentParser(description=run_audit_moteml_review_results.__doc__)
    parser.add_argument('--data-root', required=True, type=Path)
    parser.add_argument('--reviewer1', required=True, type=Path)
    parser.add_argument('--reviewer2', required=True, type=Path)
    parser.add_argument('--adjudication', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    root = args.data_root.resolve() / 'MoteML'
    folder, queue = review_inputs(root)
    plan_dir = folder.parent / 'independent_review'
    plan = json.loads((plan_dir / 'review_plan.json').read_text(encoding='utf-8-sig'))
    if plan['input_summary_sha256'] != review_digest(folder / 'ambiguity_review_summary.json'):
        raise ValueError('Review plan input changed')
    for name, expected in plan['output_sha256'].items():
        if review_digest(plan_dir / name) != expected:
            raise ValueError(f'Review template changed: {name}')
    double_ids = set(review_index(review_csv(plan_dir / 'double_review_ids.csv')))
    if len(double_ids) != 1000 or not double_ids <= set(queue):
        raise ValueError('Invalid double review plan')
    if args.reviewer1.resolve() == args.reviewer2.resolve():
        raise ValueError('Independent submissions must be separate files')

    def decision(row, person, note):
        values = [row[k].strip() for k in (person, 'relevance_label', 'is_hard_negative', note)]
        if not any(values):
            return None
        who, relevance, hard, reason = values
        if not who or not reason or relevance not in {'0', '1', 'UNKNOWN'}:
            raise ValueError('Review needs reviewer ID, label (0/1/UNKNOWN) and reason')
        if (relevance == '0' and hard not in {'0', '1'}) or (relevance == '1' and hard != '0') or (relevance == 'UNKNOWN' and hard != ''):
            raise ValueError('Invalid hard-negative flag')
        return who, relevance, hard, reason

    def submission(path, template_name, expected):
        rows = review_index(review_csv(path))
        template = review_index(review_csv(plan_dir / template_name))
        if set(rows) != expected or set(template) != expected:
            raise ValueError('Submission candidate IDs differ from plan')
        editable = {'reviewer_id', 'relevance_label', 'is_hard_negative', 'review_note'}
        result = {}
        for cid, row in rows.items():
            if set(row) != set(template[cid]) or any(row[k] != template[cid][k] for k in row if k not in editable):
                raise ValueError('Immutable review evidence changed')
            value = decision(row, 'reviewer_id', 'review_note')
            if value:
                result[cid] = value
        return result
    first = submission(args.reviewer1, 'reviewer1_template.csv', set(queue))
    second = submission(args.reviewer2, 'reviewer2_template.csv', double_ids)
    # Require disjoint reviewer identities across the two submissions.
    if {v[0].casefold() for v in first.values()} & {v[0].casefold() for v in second.values()}:
        raise ValueError('Reviewer identities must be independent')
    paired = set(first) & set(second)
    disagreements = {cid for cid in paired if first[cid][1:3] != second[cid][1:3]}
    def agreement(index, subset):
        n = len(subset)
        if not n:
            return {'n': 0, 'observed_agreement': None, 'cohen_kappa': None}
        a = Counter(first[cid][index] for cid in subset)
        b = Counter(second[cid][index] for cid in subset)
        observed = sum(first[cid][index] == second[cid][index] for cid in subset) / n
        expected = sum(a[k] * b[k] for k in a.keys() | b.keys()) / (n*n)
        return {'n': n, 'observed_agreement': observed, 'cohen_kappa': (observed-expected)/(1-expected) if expected < 1 else None,
                'confusion': {f'{x}|{y}': count for (x,y),count in Counter((first[cid][index],second[cid][index]) for cid in subset).items()}}
    adjudicated = {}
    if args.adjudication:
        for cid, row in review_index(review_csv(args.adjudication)).items():
            if cid not in double_ids:
                raise ValueError('Unexpected adjudication candidate')
            value = decision(row, 'adjudicator_id', 'adjudication_note')
            if value:
                if cid not in disagreements or value[0].casefold() in {first[cid][0].casefold(), second[cid][0].casefold()}:
                    raise ValueError('Adjudication requires disagreement and separate adjudicator')
                adjudicated[cid] = value
    final = {}
    for cid, value in first.items():
        if cid not in double_ids:
            final[cid] = value
        elif cid in paired and cid not in disagreements:
            final[cid] = value
        elif cid in adjudicated:
            final[cid] = adjudicated[cid]
    counts = Counter(v[1] for v in final.values())
    hard = sum(v[1:3] == ('0', '1') for v in final.values())
    ratio = 100*hard/counts['0'] if counts['0'] else None
    summary = dict(scope='HUMAN_BENCHMARK_REVIEW_NOT_OFFICIAL', primary_completed=len(first),
                   secondary_completed=len(second), paired_completed=len(paired),
                   double_review_percent=100*len(paired)/len(queue), disagreements=len(disagreements),
                   unresolved_disagreements=len(disagreements-set(adjudicated)), adjudicated=len(adjudicated),
                   relevance_agreement=agreement(1, paired),
                   hard_negative_agreement=agreement(2, {cid for cid in paired if first[cid][1] == second[cid][1] == '0'}),
                   resolved_benchmark_decisions=dict(counts), resolved_binary_pairs=counts['0']+counts['1'],
                   reviewed_hard_negative_percent=ratio, independent_review_completed=len(first)==5000 and len(paired)==1000 and disagreements<=set(adjudicated),
                   verified_labels_generated=0, official_test_contexts=0, official_floor_verified=False,
                   currency_verified=False, open_balance_verified=False, official_cutoff_verified=False,
                   input_sha256={'reviewer1':review_digest(args.reviewer1),'reviewer2':review_digest(args.reviewer2),
                                 'adjudication':review_digest(args.adjudication) if args.adjudication else None,
                                 'review_plan':review_digest(plan_dir/'review_plan.json')})
    output = args.output.resolve()
    if not output.is_relative_to(root) or output.suffix.lower() != '.json':
        raise ValueError('Output must be a new JSON file under MoteML data root')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as handle:
        handle.write(json.dumps(summary, indent=4)+'\n')
    print(json.dumps(summary, indent=4))


# =========================================================
# WORKFLOW REGISTRY
# =========================================================

def run_audit_moteml_benchmark_full():
    """Recompute published exact-group evidence; never certify business labels."""
    import argparse, csv, hashlib, json
    from collections import Counter, defaultdict
    from decimal import Decimal
    from pathlib import Path
    p = argparse.ArgumentParser()
    p.add_argument('--data-root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    base = a.data_root / 'MoteML'
    part = base / 'splits/week2_source_partition'
    evidence = part / 'review_evidence'
    def load(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    def rows(path):
        with path.open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    def require(ok, msg):
        if not ok: raise ValueError(msg)
    def norm(v):
        import re
        return re.sub(r'\s*&\s*', '&', ' '.join(v.upper().split()))
    prior = load(evidence / 'G1_benchmark_labels_audit.json')
    for name, h in prior['input_sha256'].items():
        require(digest(base / name) == h, 'Input checksum mismatch: '+name)
    provisional = evidence / 'G1_benchmark_labels_provisional.csv'
    require(digest(provisional) == prior['output_sha256'], 'Provisional checksum mismatch')
    meta = load(part / 'split_metadata.json')
    gen = load(part / 'candidates/candidate_generation_summary.json')
    for name in ('context_assignments','ledger_assignments'):
        require(digest(part / (name+'.csv')) == meta['output_sha256'][name], 'Split checksum mismatch')
    poolpath = part / 'candidates/draft_candidate_pool.csv'
    require(digest(poolpath) == gen['output_sha256'][poolpath.name], 'Pool checksum mismatch')
    ctxsplit = {r['context_id']:r['split'] for r in rows(part / 'context_assignments.csv')}
    ledgersplit = {r['ledger_id']:r['split'] for r in rows(part / 'ledger_assignments.csv')}
    lookup, amounts, refs, targets = {}, {}, {}, {}
    for lid in ledgersplit:
        src, region, vendor, invoice = json.loads(lid)
        key = (region,norm(vendor),invoice)
        require(key not in lookup, 'Ambiguous ledger key')
        lookup[key] = lid
    for region in ('baton-rouge','urbana'):
        folder = base / 'raw' / region
        for r in rows(folder / 'open_invoices.csv'):
            lid = lookup[(region,norm(r['vendor']),r['invoice_id'])]
            require(lid not in amounts, 'Duplicate invoice')
            amounts[lid] = Decimal(r['amount'])
        for r in rows(folder / 'payments.csv'):
            ctx = json.dumps(['MoteML',region,r['payment_id']],separators=(',',':'))
            targets[ctx] = Decimal(r['amount'])
        for r in rows(folder / 'answer_key.csv'):
            ctx = json.dumps(['MoteML',region,r['payment_id']],separators=(',',':'))
            ids = [lookup[(region,norm(r['vendor']),i.strip())] for i in r['invoice_ids'].split(';')]
            require(len(ids)==len(set(ids)) and ctx not in refs, 'Duplicate reference')
            require(sum((amounts[i] for i in ids),Decimal(0))==targets[ctx], 'Reference amount mismatch')
            require(all(ledgersplit[i]==ctxsplit[ctx] for i in ids), 'Reference split mismatch')
            refs[ctx] = set(ids)
    require(set(refs)==set(ctxsplit)==set(targets), 'Context mismatch')
    require(set(amounts)==set(ledgersplit), 'Ledger mismatch')
    selected = {r['candidate_id']:r for r in rows(provisional)}
    require(len(selected)==5000, 'Selected pair count')
    stats = defaultdict(Counter)
    found = defaultdict(set)
    seen, seen_selected, used_contexts = set(), set(), set()
    for r in rows(poolpath):
        cid, ctx, split = r['candidate_id'],r['context_id'],r['split']
        ids = json.loads(r['ledger_ids'])
        require(cid not in seen and ids and len(ids)==len(set(ids)), 'Duplicate or empty candidate')
        seen.add(cid); used_contexts.add(ctx)
        require(ctxsplit[ctx]==split and all(ledgersplit[i]==split for i in ids), 'Candidate leakage')
        total = sum((amounts[i] for i in ids),Decimal(0))
        gap = abs(targets[ctx]-total)
        require(total==Decimal(r['ledger_total']) and gap==Decimal(r['amount_difference']) and targets[ctx]==abs(Decimal(r['bank_amount'])), 'Amount mismatch')
        members = set(ids)
        label = '1' if members==refs[ctx] else '0' if not members & refs[ctx] else 'UNKNOWN'
        stats[split][label]+=1
        if label=='1': found[split].add(ctx)
        if cid in selected:
            s = selected[cid]
            require(s['context_id']==ctx and s['split']==split=='draft_train' and s['benchmark_exact_group_label']==label,'Selected label mismatch')
            seen_selected.add(cid)
    require(seen_selected==set(selected) and used_contexts==set(refs), 'Incomplete pool or selected evidence')
    primary=rows(part/'independent_review/reviewer1_template.csv')
    secondary=rows(part/'independent_review/reviewer2_template.csv')
    result = {'scope':'PUBLISHED_EXACT_GROUP_RECOMPUTATION_NOT_OFFICIAL','checked_raw_and_partition_inputs':len(prior['input_sha256']), 'candidate_pairs_recomputed':len(seen),'selected_pairs_recomputed':len(seen_selected),'reference_amounts_recomputed':len(refs),'splits':{s:{'contexts':sum(v==s for v in ctxsplit.values()),'reference_found_contexts':len(found[s]),'exact_group_pairs':stats[s]['1'],'disjoint_group_pairs':stats[s]['0'],'partial_overlap_unknown_pairs':stats[s]['UNKNOWN']} for s in sorted(set(ctxsplit.values()))},'primary_completed':sum(bool(r['reviewer_id'] and r['relevance_label']) for r in primary),'secondary_completed':sum(bool(r['reviewer_id'] and r['relevance_label']) for r in secondary),'official_labels':0,'official_test_contexts':0,'no_match_verified':False,'g0':'PENDING','g1':'NOT_COMPLETED','input_sha256':{'pool':digest(poolpath),'provisional':digest(provisional),**prior['input_sha256']}}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=4)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=4))


WORKFLOWS = {
    "audit_moteml_benchmark_full": run_audit_moteml_benchmark_full,
    'validate_benchrec_labels': run_validate_benchrec_labels,
    'validate_moteml_labels': run_validate_moteml_labels,
    'audit_moteml_history': run_audit_moteml_history,
    'audit_moteml_review_evidence': run_audit_moteml_review_evidence,
    'prepare_moteml_ambiguity_review': run_prepare_moteml_ambiguity_review,
    'prepare_moteml_independent_review': run_prepare_moteml_independent_review,
    'audit_moteml_review_results': run_audit_moteml_review_results,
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
