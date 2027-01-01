"""TV4 ACC-AI-01: offline Baltimore payment allocation evidence, not official test."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict, Counter
from decimal import Decimal
from pathlib import Path

SOURCE_URL = 'https://services1.arcgis.com/UWYHeuuJISiGmgXx/arcgis/rest/services/OpenCheckbookFY2022_Through_Present/FeatureServer/0/query'
FILES = ('payment_sample.json', 'group_completeness.csv', 'group_balance_audit.csv', 'eligible_payment_groups.csv')


def read_index(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    index = {row['CheckNumber']: row for row in rows}
    if len(index) != len(rows):
        raise ValueError(f'Duplicate group: {path.name}')
    return index


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prepare(raw, out):
    paths = {name: raw / name for name in FILES}
    hashes = {name: digest(path) for name, path in paths.items()}
    data = json.loads(paths[FILES[0]].read_text(encoding='utf-8-sig'), parse_float=Decimal)
    groups = defaultdict(list)
    ids = set()
    for feature in data['features']:
        row = feature['attributes']
        require(row['ID'] not in ids, 'Duplicate source row ID')
        ids.add(row['ID'])
        require(bool(str(row['Check_Number']).strip()) and row['Check_Number'] is not None, 'Missing check number')
        require(isinstance(row['Payment_Date'], int), 'Invalid payment date')
        for name in ('Payment_Amount', 'Payment_Amount_split'):
            row[name] = Decimal(str(row[name]))
            require(row[name].is_finite(), 'Non-finite amount')
        groups[row['Check_Number']].append(row)
    completeness, balances, eligible = [read_index(paths[name]) for name in FILES[1:]]
    require(set(groups) == set(completeness) == set(balances), 'Audit group coverage mismatch')
    audit, references, contexts, allocations = [], [], [], []
    balanced_keys = set()
    for key, rows in sorted(groups.items()):
        comp, old = completeness[key], balances[key]
        count = len(rows)
        source_count = int(comp['SourceRows'])
        complete = count == source_count
        totals = {row['Payment_Amount'] for row in rows}
        dates = {row['Payment_Date'] for row in rows}
        total = rows[0]['Payment_Amount']
        allocated = sum((row['Payment_Amount_split'] for row in rows), Decimal(0))
        balanced = len(totals) == len(dates) == 1 and total == allocated
        require(int(comp['SampleRows']) == count and (comp['Complete'] == 'True') == complete, 'Completeness mismatch')
        require(int(old['InvoiceCount']) == count and Decimal(old['PaymentTotal']) == total and Decimal(old['AllocationTotal']) == allocated and Decimal(old['Difference']) == total-allocated and (old['Balanced'] == 'True') == balanced, 'Balance audit mismatch')
        if complete and balanced:
            balanced_keys.add(key)
        reasons = []
        if not complete: reasons.append('INCOMPLETE_SOURCE_GROUP')
        if not balanced: reasons.append('UNBALANCED_OR_INCONSISTENT')
        if total <= 0 or any(row['Payment_Amount_split'] <= 0 for row in rows): reasons.append('NONPOSITIVE_AMOUNT')
        invoice_tokens = [''.join(str(row['Supplier_Invoice_Number'] or '').lower().split()) for row in rows]
        if any(not token or 'noinvoice' in token for token in invoice_tokens): reasons.append('MISSING_INVOICE_REFERENCE')
        if len(set(invoice_tokens)) != count: reasons.append('REPEATED_INVOICE_REFERENCE')
        # Hash only for local grouping; this is not a guarantee of anonymization.
        context_id = 'Baltimore:' + hashlib.sha256(key.encode()).hexdigest()
        audit.append(dict(context_id=context_id, sample_rows=count, source_rows=source_count, complete=complete, balanced=balanced, reasons=';'.join(reasons), status='HELD' if reasons else 'ALLOCATION_EVIDENCE_ONLY'))
        if reasons:
            continue
        contexts.append(dict(context_id=context_id, payment_date_epoch_ms=rows[0]['Payment_Date'], recorded_payment_amount=str(total), currency='', currency_status='UNVERIFIED', open_balance_status='UNVERIFIED', cutoff_status='UNVERIFIED', split='external_development_evidence'))
        allocation_ids = []
        for row in sorted(rows, key=lambda item: item['ID']):
            allocation_id = 'Baltimore:allocation:' + str(row['ID'])
            allocation_ids.append(allocation_id)
            allocations.append(dict(allocation_id=allocation_id, recorded_allocated_amount=str(row['Payment_Amount_split']), invoice_date='', open_amount='', amount_status='RECORDED_PAYMENT_ALLOCATION_NOT_OPEN_BALANCE'))
        references.append(dict(context_id=context_id, allocation_ids=json.dumps(allocation_ids, separators=(',', ':')), evidence_status='PUBLISHED_ALLOCATION_GROUP', official_label='', reviewer_id=''))
    require(balanced_keys == set(eligible), 'Eligible group list mismatch')
    for key in balanced_keys:
        require(eligible[key] == balances[key], 'Eligible group audit mismatch')
    require({name: digest(path) for name, path in paths.items()} == hashes, 'Input changed during audit')
    out.mkdir(parents=True, exist_ok=True)
    output = [('group_screening.csv', audit, ['context_id','sample_rows','source_rows','complete','balanced','reasons','status']), ('payment_contexts.csv', contexts, ['context_id','payment_date_epoch_ms','recorded_payment_amount','currency','currency_status','open_balance_status','cutoff_status','split']), ('allocation_records.csv', allocations, ['allocation_id','recorded_allocated_amount','invoice_date','open_amount','amount_status']), ('historical_allocation_references.csv', references, ['context_id','allocation_ids','evidence_status','official_label','reviewer_id'])]
    for name, rows, fields in output:
        write_csv(out / name, rows, fields)
    summary = dict(scope='BALTIMORE_EXTERNAL_DEVELOPMENT_EVIDENCE_NOT_OFFICIAL_TEST', source_url=SOURCE_URL, raw_rows=len(ids), observed_groups=len(groups), complete_balanced_groups=len(balanced_keys), screened_contexts=len(contexts), screened_allocation_rows=len(allocations), held_groups=len(groups)-len(contexts), hold_reason_counts=dict(Counter(reason for row in audit for reason in row['reasons'].split(';') if reason)), single_allocation_contexts=sum(row['sample_rows']==1 and not row['reasons'] for row in audit), multiple_allocation_contexts=sum(row['sample_rows']>1 and not row['reasons'] for row in audit), source_counts_basis='USER_EXPORTED_API_COUNTS_NOT_REQUERIED', source_rights='PENDING_VERIFICATION', official_test_contexts=0, official_labels=0, no_match_verified=False, cold_start_verified=False, cross_source_leakage_verified=False, g0='PENDING', g1='NOT_COMPLETED', input_sha256=hashes, output_sha256={name:digest(out/name) for name,_,_ in output})
    (out/'baltimore_evidence_summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', required=True, type=Path)
    args = parser.parse_args()
    base = args.data_root / 'Baltimore'
    print(json.dumps(prepare(base/'raw', base/'evidence'), indent=2))
