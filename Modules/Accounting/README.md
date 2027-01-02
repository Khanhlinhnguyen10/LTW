# Phân hệ Kế toán (`Modules/Accounting`)

Phân hệ **Kế toán (Accounting)** thuộc hệ thống **ERP.Core (Laravel 13)**, thiết kế theo kiến trúc module cô lập (100% mã nguồn nằm trong `Modules/Accounting/`), hỗ trợ đa hệ quản trị CSDL (MySQL, PostgreSQL, SQL Server) và chế độ vận hành ngoại tuyến.

## 1. Phạm vi chức năng
- **Nền tảng lõi & Danh mục (TV1):** Đơn vị kế toán (`acc_entities`), Danh mục tài khoản chuẩn Thông tư 200 (`acc_accounts`), Kỳ kế toán (`acc_periods`), Nhật ký kiểm toán chỉ ghi mới (`acc_audit_logs`), Phân quyền 3 vai trò (`Kế toán viên`, `Kế toán trưởng`, `Kiểm soát viên`).
- **ACC-MF-01 & ACC-MF-02 (TV2):** Sổ cái & Bút toán kép (`acc_journal_entries`, `acc_journal_lines`), Hạch toán hóa đơn AR/AP/Credit Note & Công nợ mở (`acc_invoice_postings`, `acc_open_items`).
- **ACC-MF-03 & ACC-MF-04 (TV3):** Đề nghị thanh toán, phân bổ công nợ & Đối soát sao kê ngân hàng (`acc_payment_requests`, `acc_payment_allocations`, `acc_bank_statements`, `acc_bank_statement_lines`, `acc_reconciliations`).
- **ACC-MF-05 (TV1):** Khóa kỳ kế toán, ảnh chụp báo cáo bất biến (`acc_period_snapshots`) kèm checksum SHA256.
- **ACC-AI-01 (TV4):** Mô hình AI gợi ý đối soát ngân hàng (`Modules/Accounting/AI/bank_reconciliation/`).
- **ACC-AI-02 (TV5):** Mô hình AI dự báo dòng tiền (`Modules/Accounting/AI/cash_forecast/`).

## 2. Cấu trúc thư mục chính
```text
Modules/Accounting/
├── AI/                  # Pipeline dữ liệu, huấn luyện và đánh giá AI-01 & AI-02
├── Config/              # Cấu hình phân hệ và tham số nghiệp vụ (options.php)
├── Database/
│   ├── Migrations/      # 15 bảng acc_* tương thích đa DBMS
│   └── Seeders/         # AccountingRoleSeeder, AccountingCoreSeeder
├── Docs/                # Tài liệu đặc tả, ERD và phân tích các luồng
├── Http/Controllers/    # Bộ điều khiển giao diện Kế toán
├── Models/              # Eloquent Models (bất biến cho AuditLog, PeriodSnapshot)
├── Policies/            # Phân quyền chi tiết theo vai trò & tách lập/duyệt
├── Providers/           # ModuleServiceProvider
├── Resources/views/     # Giao diện Blade dùng CSS cục bộ (không phụ thuộc CDN)
├── Routes/              # Routes /modules/accounting và /modules/accounting/examples
├── Services/            # Dịch vụ nghiệp vụ kế toán
└── Tests/               # Kịch bản kiểm thử tự động (verify_week2_core.php)
```

## 3. Khởi chạy & Kiểm thử (Docker MySQL)
```bash
# Khởi động container
docker compose --profile mysql up -d

# Chạy migration và seed dữ liệu nền (vai trò + đơn vị + 11 TK TT200 + kỳ mẫu)
docker compose --profile mysql exec -T app php artisan migrate --force
docker compose --profile mysql exec -T app php artisan db:seed --class="Modules\\Accounting\\Database\\Seeders\\AccountingRoleSeeder"
docker compose --profile mysql exec -T app php artisan db:seed --class="Modules\\Accounting\\Database\\Seeders\\AccountingCoreSeeder"

# Chạy kiểm thử nền tảng Tuần 2
docker compose --profile mysql exec -T app php Modules/Accounting/Tests/verify_week2_core.php
```

- Giao diện phân hệ: `http://localhost:8080/modules/accounting`
- Màn hình Examples mẫu: `http://localhost:8080/modules/accounting/examples`
