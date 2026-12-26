# 04. Đề xuất thiết kế cơ sở dữ liệu

## 1. Mục tiêu thiết kế
Xác định các nhóm dữ liệu cần lưu cho MF-03 và MF-04. Đây là mô hình logic đề xuất ở Tuần 1, chưa phải migration hoặc schema được triển khai.

## 2. Nguyên tắc
- Dùng khóa chính ổn định; khóa ngoại thể hiện quan hệ dữ liệu.
- Các trường tiền sử dụng kiểu decimal có precision/scale thống nhất; không dùng float.
- Có `created_at`, `updated_at` và thông tin người tạo/cập nhật phù hợp.
- Trạng thái cần được kiểm soát bằng danh sách giá trị thống nhất.
- Có khóa chống trùng và chỉ mục phục vụ truy vấn.
- Cần rà soát kiểu dữ liệu/constraint để tương thích MySQL, PostgreSQL và SQL Server.
- Không sao chép dữ liệu nhà cung cấp, tài khoản, hóa đơn, bút toán nếu các dữ liệu này đã thuộc module khác; ưu tiên tham chiếu ID.

## 3. Nhóm dữ liệu MF-03

### 3.1 `payment_requests` – Đề nghị thanh toán
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| request_no | Mã đề nghị duy nhất |
| vendor_id | Nhà cung cấp được tham chiếu từ module quản lý nhà cung cấp |
| request_date | Ngày lập đề nghị |
| currency_code | Mã tiền tệ |
| total_amount | Tổng số tiền đề nghị |
| debt_payment_amount | Phần phân bổ để thanh toán công nợ |
| advance_amount | Phần trả trước nếu có |
| beneficiary_account_ref | Tham chiếu tài khoản thụ hưởng đã được xác minh |
| payment_description | Nội dung thanh toán |
| status | Trạng thái đề nghị |
| created_by | Người lập |
| submitted_at | Thời điểm gửi duyệt |
| approved_by / approved_at | Người duyệt và thời điểm duyệt |
| rejected_reason | Lý do từ chối nếu có |

### 3.2 `payment_request_allocations` – Chi tiết phân bổ thanh toán
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| payment_request_id | Đề nghị thanh toán |
| payable_reference_id | Tham chiếu hóa đơn/khoản phải trả |
| allocated_amount | Số tiền phân bổ vào khoản nợ |
| currency_code | Tiền tệ |
| created_at | Thời điểm tạo |

### 3.3 `payment_confirmations` – Xác nhận thanh toán
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| payment_request_id | Đề nghị liên quan |
| bank_transaction_ref | Mã giao dịch ngân hàng/tham chiếu ngoài |
| paid_amount | Số tiền được xác nhận |
| currency_code | Tiền tệ |
| paid_at | Thời điểm thanh toán |
| evidence_ref | Tham chiếu chứng từ/bằng chứng |
| verification_status | Trạng thái xác minh |
| verified_by / verified_at | Người và thời điểm xác minh |

### 3.4 `payment_approval_histories` – Lịch sử duyệt
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| payment_request_id | Đề nghị liên quan |
| action | Submitted / Approved / Rejected / Cancelled |
| actor_id | Người thực hiện |
| action_at | Thời điểm |
| note | Ghi chú/lý do |

## 4. Nhóm dữ liệu MF-04

### 4.1 `bank_statement_imports` – Lần nhập sao kê
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| bank_account_ref | Tham chiếu tài khoản ngân hàng |
| source_file_name | Tên file nguồn |
| file_checksum | Dấu kiểm tra file để hỗ trợ phát hiện tải lại |
| period_from / period_to | Khoảng thời gian sao kê |
| imported_by / imported_at | Người và thời điểm nhập |
| status | Trạng thái lần nhập |

### 4.2 `bank_transactions` – Dòng giao dịch ngân hàng
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| statement_import_id | Lần nhập sao kê |
| external_transaction_id | Mã giao dịch từ ngân hàng nếu có |
| transaction_date | Ngày giao dịch |
| value_date | Ngày giá trị nếu ngân hàng cung cấp |
| direction | IN hoặc OUT |
| amount | Số tiền giao dịch |
| currency_code | Tiền tệ |
| description | Nội dung giao dịch |
| reference_code | Mã tham chiếu |
| counterparty_name | Tên đối tác nếu có |
| duplicate_fingerprint | Dấu nhận diện trùng được chuẩn hóa |
| reconciliation_status | Unmatched / Partially Matched / Matched / Exception |

### 4.3 `reconciliation_sessions` – Phiên đối soát
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| bank_account_ref | Tài khoản ngân hàng |
| period_from / period_to | Khoảng thời gian |
| status | Draft / In Progress / Completed |
| created_by | Người tạo |
| started_at / completed_at | Thời điểm bắt đầu/kết thúc |

### 4.4 `reconciliation_matches` – Nhóm/phiên ghép
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| reconciliation_session_id | Phiên đối soát |
| bank_transaction_id | Giao dịch ngân hàng |
| match_status | Proposed / Confirmed / Reversed |
| confirmed_by / confirmed_at | Người và thời điểm xác nhận |
| note | Ghi chú |

### 4.5 `reconciliation_match_items` – Chi tiết các khoản được ghép
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| reconciliation_match_id | Nhóm ghép |
| ledger_entry_line_ref | Tham chiếu dòng bút toán sổ cái |
| matched_amount | Số tiền ghép |
| currency_code | Tiền tệ |

### 4.6 `reconciliation_audit_logs` – Lịch sử đối soát
| Trường đề xuất | Ý nghĩa |
|---|---|
| id | Khóa chính |
| reconciliation_session_id | Phiên liên quan |
| entity_type / entity_id | Đối tượng bị tác động |
| action | Hành động |
| actor_id | Người thực hiện |
| action_at | Thời điểm |
| old_value / new_value | Giá trị trước/sau ở dạng dữ liệu audit phù hợp |
| reason | Lý do |

## 5. Khóa, ràng buộc và chỉ mục đề xuất
- `payment_requests.request_no`: unique.
- `payment_request_allocations.payment_request_id`: foreign key đến đề nghị.
- `payment_confirmations.payment_request_id`: foreign key đến đề nghị; cần quy định có cho phép nhiều lần xác nhận một đề nghị hay không.
- `bank_transactions.statement_import_id`: foreign key đến lần nhập sao kê.
- `bank_transactions`: unique theo tài khoản + mã giao dịch ngoài khi mã này có giá trị; nếu mã ngoài không có, dùng fingerprint theo chính sách đã thống nhất.
- `reconciliation_matches.bank_transaction_id`: index; không đặt unique nếu nghiệp vụ cho phép một giao dịch ngân hàng được ghép nhiều phần.
- `reconciliation_match_items.ledger_entry_line_ref`: index; kiểm soát tổng phân bổ bằng transaction/locking, không chỉ dựa vào kiểm tra ở giao diện.
- Index theo nhà cung cấp, trạng thái, ngày giao dịch, tài khoản ngân hàng và phiên đối soát.

## 6. Những điểm cần chốt trước khi tạo schema thật
1. Tên và cấu trúc bảng công nợ/hóa đơn/bút toán hiện có trong các module liên quan.
2. ID tham chiếu dùng chung giữa các module.
3. Một đề nghị có thể được xác nhận thanh toán nhiều đợt hay không.
4. Chính sách nhận diện giao dịch trùng khi ngân hàng không cung cấp mã giao dịch ổn định.
5. Quy tắc phí ngân hàng và chênh lệch tỷ giá.
6. Quy tắc ghép nhiều giao dịch và hủy ghép.
7. Quy ước audit log chung của dự án.

