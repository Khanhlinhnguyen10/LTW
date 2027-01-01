# TV3 – Tuần 2 (dự thảo review)
Phạm vi ACC-FR-03/04, ACC-MF-03/04, ACC-AC-03/04, RQ-CORE-03/04: nền tảng 5 bảng theo CORE_ERD mục 4, model và validator OUT cơ bản. Không phải nghiệm thu đầy đủ. Nguồn: REQUIREMENTS.md của Accounting, CORE_ERD.md, APPROVAL.md, CUSTOMIZATION_GUIDE.md; cần bổ sung dẫn chứng phần mềm tham khảo và mục MF03/04 vào CUSTOMIZATION.md chung trước PR.

G0 chưa xác nhận: decimal(18,2), policy phí, hạn mức, ACL, tài khoản, advance riêng. Không chạy migration trước khi Leader duyệt và xác nhận migration phụ thuộc acc_entities, users, acc_open_items, acc_journal_lines đã tồn tại. Không sửa migration đã chạy; down chỉ dùng trên môi trường thử nghiệm chưa có dữ liệu cần giữ. Không ghi đè file có sẵn. Các tên cột là đề xuất.

Tuần sau: service giao dịch/locking, audit, quyền theo entity và record, chống trùng bằng chứng và fingerprint thực tế, advance riêng, nhập sao kê qua queue, UI, validator IN/OUT và kiểm tra công nợ/tiền tệ/kỳ, test tích hợp. Chưa có route ghi dữ liệu. Không AI API/model/dataset.

## Trao đổi TV4
- Partial: acc_open_items thuộc TV2; acc_payment_allocations.allocated_amount chỉ tính thanh toán đã xác nhận. Số dư đối soát khác số dư công nợ. Tên cột số dư TV2 chưa chốt.
- Group: acc_reconciliations.bank_statement_line_id, journal_line_id, match_group_ref, matched_amount; 2 triệu + 3 triệu = 5 triệu.
- Fee: fee_amount đề xuất theo dòng phân bổ, chỉ ghi phí một lần trong nhóm; 5 triệu + 11 nghìn = 5.011 triệu OUT. Policy và cách biểu diễn phí riêng chưa chốt; không áp dụng cho IN.
- Cutoff: transaction_date, imported_at, created_at, confirmed_at; posting_date từ TV2. Chỉ dùng dữ liệu thực sự có sẵn tại cutoff, cần snapshot bất biến và lịch sử trạng thái; timestamps đơn lẻ không đủ. input_snapshot/cutoff là trường hợp đồng logic, không phải cột mới đã chốt.

## Kiểm tra
PHP lint và kiểm tra validator độc lập; chưa chạy Laravel migration/test trên repo thật. Không tuyên bố PASS ACC-AC.

## Bổ sung bản 2
PaymentRequestService và ReconciliationService chỉ kiểm tra/preview thuần túy, không ghi DB. Validator bổ sung IN (sao kê net + phí = gross; phần còn lại trả về là gross, không phải số dư sao kê). Không dùng để xác nhận nghiệp vụ khi G0 chưa duyệt. Kết quả kiểm tra số học là kiểm tra độc lập, không thay thế test Laravel. Hồ sơ CUSTOMIZATION.md chung cần bổ sung trước PR. Chưa có locking thực tế, dedup nguồn hoặc test Laravel; unique idempotency và version chỉ là nền tảng. Không tuyên bố đủ nghiệm thu.
