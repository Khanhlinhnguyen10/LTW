# ERP.Core – HỒ SƠ CẤU HÌNH KHO MÃ NGUỒN VÀ HƯỚNG DẪN THÀNH VIÊN

## 1. Mục tiêu

Thiết lập môi trường làm việc nhóm cho phân hệ Accounting trên GitHub, bảo đảm mỗi thành viên có một bản sao mã nguồn riêng để phát triển độc lập, hạn chế xung đột mã nguồn và kiểm soát việc tích hợp vào repository chính.

Các mục tiêu cụ thể:

- Thiết lập repository cá nhân (Fork) cho từng thành viên.
- Phân biệt repository cá nhân và repository gốc của dự án.
- Hướng dẫn 4 thành viên tạo bản sao mã nguồn riêng.
- Thiết lập kết nối giữa repository cá nhân (`origin`) và repository gốc (`upstream`).
- Thống nhất quy trình tạo nhánh, commit, push và gửi Pull Request.
- Bảo đảm chỉ nhóm trưởng thực hiện tích hợp và merge vào nhánh chính của repository gốc.

## 2. Thông tin kho mã nguồn

| Nội dung | Thông tin |
|---|---|
| Repository gốc (Upstream) | https://github.com/ChienNguyensrdn/project-php-hk1-2026 |
| Repository cá nhân của nhóm trưởng (Origin) | https://github.com/Khanhlinhnguyen10/LTW |
| Nhánh chính | `main` |
| Phân hệ phụ trách | Accounting |
| Số thành viên | 5 (1 nhóm trưởng và 4 thành viên) |
| Hình thức phát triển | Fork repository riêng |
| Phương thức tích hợp | Pull Request |

## 3. Nguyên tắc làm việc với GitHub

### 3.1. Phân biệt repository

- **Upstream:** Repository gốc do nhóm dự án quản lý.
- **Origin:** Repository Fork riêng của từng thành viên.
- **Main:** Nhánh chính chứa mã nguồn ổn định.
- **Feature branch:** Nhánh riêng để mỗi thành viên phát triển chức năng.

Mỗi thành viên làm việc trên Fork của mình, không tự ý push trực tiếp vào nhánh `main` của repository gốc.

### 3.2. Quy định tích hợp mã nguồn

1. Mỗi thành viên phát triển trên repository cá nhân.
2. Mỗi công việc nên được thực hiện trên một nhánh riêng.
3. Thành viên phải kiểm tra mã nguồn trước khi commit.
4. Thành viên gửi Pull Request khi hoàn thành công việc.
5. Pull Request phải mô tả nội dung thay đổi, file bị ảnh hưởng và kết quả kiểm thử.
6. Nhóm trưởng chịu trách nhiệm xem xét, tích hợp và merge vào repository gốc.
7. Không tự ý chỉnh sửa các thành phần dùng chung khi chưa đối chiếu `CUSTOMIZATION_GUIDE.md`.

## 4. Hướng dẫn 4 thành viên tạo bản sao riêng

### Bước 1. Fork repository gốc

Mỗi thành viên thực hiện:

1. Truy cập repository gốc:
   https://github.com/ChienNguyensrdn/project-php-hk1-2026
2. Đăng nhập tài khoản GitHub cá nhân.
3. Nhấn nút **Fork**.
4. Chọn tài khoản cá nhân làm nơi lưu bản sao.
5. Nhấn **Create fork**.

Kết quả: Mỗi thành viên có một repository riêng thuộc tài khoản GitHub của mình.

### Bước 2. Clone repository cá nhân

Mở PowerShell hoặc Terminal và chạy:

```bash
git clone https://github.com/<username>/<repository>.git
```

Di chuyển vào thư mục dự án:

```bash
cd <repository>
```

### Bước 3. Kết nối repository gốc

Thêm repository gốc làm `upstream`:

```bash
git remote add upstream https://github.com/ChienNguyensrdn/project-php-hk1-2026.git
```

Kiểm tra kết nối:

```bash
git remote -v
```

Kết quả cần có:

- `origin`: Repository Fork cá nhân.
- `upstream`: Repository gốc của dự án.

### Bước 4. Đồng bộ mã nguồn

Trước khi bắt đầu công việc, thành viên cần đồng bộ nhánh chính:

```bash
git fetch upstream
git switch main
git merge upstream/main
```

Nếu repository cá nhân đã có thay đổi riêng trên `main`, cần kiểm tra và xử lý trước khi đồng bộ, không ghi đè dữ liệu đang làm.

### Bước 5. Tạo nhánh làm việc riêng

Ví dụ thành viên thực hiện công việc liên quan đến Accounting:

```bash
git switch -c feature/accounting-<ten-cong-viec>
```

Mỗi thành viên sử dụng tên nhánh riêng để tránh trùng lặp và thuận tiện quản lý.

### Bước 6. Commit và push mã nguồn

Sau khi hoàn thành công việc:

```bash
git status
git add <file-can-thay-doi>
git commit -m "feat(accounting): <mo-ta-cong-viec>"
git push -u origin feature/accounting-<ten-cong-viec>
```

Không sử dụng `git add .` một cách tùy tiện khi chưa kiểm tra các file nhạy cảm như `.env`, dữ liệu cá nhân và file mật khẩu.

### Bước 7. Tạo Pull Request

1. Truy cập repository cá nhân trên GitHub.
2. Chọn **Compare & pull request**.
3. Chọn:
   - Base repository: Repository gốc.
   - Base branch: `main`.
   - Head repository: Repository cá nhân.
   - Compare branch: Nhánh vừa phát triển.
4. Mô tả chi tiết nội dung thay đổi.
5. Gửi Pull Request để nhóm trưởng xem xét.

## 5. Phân công trách nhiệm

| Thành viên | Trách nhiệm |
|---|---|
| Thành viên 1 – Nhóm trưởng | Thiết lập quy trình GitHub, hướng dẫn 4 thành viên Fork, Clone, quản lý nhánh và tích hợp Pull Request. |
| Thành viên 2 | Tạo Fork riêng, Clone dự án và phát triển phần dữ liệu MF-01, MF-02. |
| Thành viên 3 | Tạo Fork riêng, Clone dự án và phát triển phần dữ liệu MF-03, MF-04. |
| Thành viên 4 | Tạo Fork riêng, Clone dự án và thực hiện công việc chuẩn bị dữ liệu AI-01. |
| Thành viên 5 | Tạo Fork riêng, Clone dự án và thực hiện công việc chuẩn bị dữ liệu AI-02. |

## 6. Checklist kiểm tra hoàn thành

| STT | Công việc | Kết quả cần đạt | Trạng thái |
|---|---|---|---|
| 1 | Xác định repository gốc | Có địa chỉ upstream chính xác | Đã thực hiện |
| 2 | Thiết lập repository cá nhân | Có Fork riêng của nhóm trưởng | Đã thực hiện |
| 3 | Cấu hình `origin` | Trỏ đến repository cá nhân | Đã thực hiện |
| 4 | Cấu hình `upstream` | Trỏ đến repository gốc | Đã thực hiện |
| 5 | Thống nhất nhánh chính | Sử dụng `main` | Đã thực hiện |
| 6 | Soạn hướng dẫn Fork và Clone | Có hướng dẫn cho 4 thành viên | Đã soạn |
| 7 | Hướng dẫn tạo nhánh riêng | Có quy trình thống nhất | Đã soạn |
| 8 | Hướng dẫn commit và push | Có quy trình thực hiện | Đã soạn |
| 9 | Hướng dẫn Pull Request | Có quy trình gửi và tích hợp | Đã soạn |
| 10 | Bốn thành viên tạo Fork riêng | Có đủ 4 repository cá nhân | Chờ xác nhận |
| 11 | Bốn thành viên Clone dự án | Có đủ 4 bản sao trên máy cá nhân | Chờ xác nhận |
| 12 | Kiểm tra kết nối GitHub | Các thành viên cấu hình đúng origin/upstream | Chờ xác nhận |

## 7. Tiêu chí nghiệm thu

Công việc được xem là hoàn thành khi:

- Nhóm trưởng có repository cá nhân và kết nối đúng với repository gốc.
- Bốn thành viên có Fork riêng.
- Bốn thành viên Clone được dự án về máy tính.
- Các thành viên cấu hình đúng `origin` và `upstream`.
- Mỗi thành viên biết cách tạo nhánh, commit và push.
- Các thành viên biết gửi Pull Request về repository gốc.
- Nhóm thống nhất quy định chỉ nhóm trưởng tích hợp và merge vào nhánh chính.

## 8. Kết luận

Việc thiết lập kho mã nguồn và quy trình làm việc trên GitHub giúp nhóm phát triển phân hệ Accounting theo hướng độc lập nhưng vẫn thống nhất. Mỗi thành viên chịu trách nhiệm đối với phần mã nguồn của mình, trong khi nhóm trưởng quản lý quá trình kiểm tra và tích hợp nhằm hạn chế xung đột và bảo đảm tính ổn định của dự án.

**Lưu ý:** Hồ sơ này ghi nhận quy trình và những cấu hình đã có bằng chứng. Những công việc liên quan đến Fork, Clone và kiểm tra trên máy của 4 thành viên chỉ được đánh dấu hoàn thành sau khi có kết quả xác nhận thực tế.