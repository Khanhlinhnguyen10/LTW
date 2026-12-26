# 05. Sơ đồ quan hệ dữ liệu (ERD) đề xuất


```mermaid
erDiagram
    PAYMENT_REQUESTS ||--o{ PAYMENT_REQUEST_ALLOCATIONS : contains
    PAYMENT_REQUESTS ||--o{ PAYMENT_CONFIRMATIONS : has
    PAYMENT_REQUESTS ||--o{ PAYMENT_APPROVAL_HISTORIES : records

    BANK_STATEMENT_IMPORTS ||--o{ BANK_TRANSACTIONS : imports
    RECONCILIATION_SESSIONS ||--o{ RECONCILIATION_MATCHES : groups
    BANK_TRANSACTIONS ||--o{ RECONCILIATION_MATCHES : reconciled_by
    RECONCILIATION_MATCHES ||--o{ RECONCILIATION_MATCH_ITEMS : contains
    RECONCILIATION_SESSIONS ||--o{ RECONCILIATION_AUDIT_LOGS : records

    PAYMENT_REQUESTS {
        bigint id PK
        string request_no UK
        bigint vendor_id FK
        decimal total_amount
        decimal debt_payment_amount
        decimal advance_amount
        string currency_code
        string status
    }
    PAYMENT_REQUEST_ALLOCATIONS {
        bigint id PK
        bigint payment_request_id FK
        string payable_reference_id
        decimal allocated_amount
        string currency_code
    }
    PAYMENT_CONFIRMATIONS {
        bigint id PK
        bigint payment_request_id FK
        string bank_transaction_ref
        decimal paid_amount
        datetime paid_at
        string verification_status
    }
    PAYMENT_APPROVAL_HISTORIES {
        bigint id PK
        bigint payment_request_id FK
        string action
        bigint actor_id
        datetime action_at
    }
    BANK_STATEMENT_IMPORTS {
        bigint id PK
        string bank_account_ref
        string source_file_name
        string file_checksum
        date period_from
        date period_to
        string status
    }
    BANK_TRANSACTIONS {
        bigint id PK
        bigint statement_import_id FK
        string external_transaction_id
        date transaction_date
        string direction
        decimal amount
        string currency_code
        string duplicate_fingerprint
        string reconciliation_status
    }
    RECONCILIATION_SESSIONS {
        bigint id PK
        string bank_account_ref
        date period_from
        date period_to
        string status
    }
    RECONCILIATION_MATCHES {
        bigint id PK
        bigint reconciliation_session_id FK
        bigint bank_transaction_id FK
        string match_status
        bigint confirmed_by
        datetime confirmed_at
    }
    RECONCILIATION_MATCH_ITEMS {
        bigint id PK
        bigint reconciliation_match_id FK
        string ledger_entry_line_ref
        decimal matched_amount
        string currency_code
    }
    RECONCILIATION_AUDIT_LOGS {
        bigint id PK
        bigint reconciliation_session_id FK
        string entity_type
        string entity_id
        string action
        bigint actor_id
        datetime action_at
    }
```

## Quan hệ chính
- Một đề nghị thanh toán có nhiều dòng phân bổ, nhiều lịch sử duyệt và có thể có một hoặc nhiều xác nhận thanh toán (cần nhóm xác nhận chính sách thanh toán nhiều đợt).
- Một lần nhập sao kê có nhiều dòng giao dịch ngân hàng.
- Một phiên đối soát có nhiều nhóm ghép.
- Một giao dịch ngân hàng có thể được ghép theo nhiều phần nếu nghiệp vụ cho phép.
- Một nhóm ghép có nhiều dòng chi tiết tham chiếu đến bút toán sổ cái.
- Một phiên đối soát có nhiều bản ghi lịch sử.

## Ghi chú
Sơ đồ chưa thể hiện các bảng dùng chung như người dùng, vai trò, nhà cung cấp, tài khoản ngân hàng, hóa đơn, công nợ và sổ cái vì các bảng này cần lấy theo thiết kế module sở hữu dữ liệu.
