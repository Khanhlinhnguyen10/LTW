# ACC-AI-02 - TỔNG QUAN TUẦN 2 (GD1-GD7)


**Phân hệ:** Accounting - AI Cash Forecast

**Thành viên:** TV5

**Nhánh:** `feat/accounting-ACC-AI-02-cash-forecast-tv5`

**Run ID:** `20261231T034318020623Z`

**Phạm vi:** Exploratory Pilot B - dữ liệu Berka thật,
72/110 features.

> Báo cáo tổng hợp tự động từ kết quả thực nghiệm local.
> Không khẳng định hoàn thành MAIN 110 features, B2 AR/AP
> hoặc các cổng G0/G1 chính thức.
> Final test không được đánh giá.


## 1. Mục tiêu Tuần 2

Chạy hai baseline, huấn luyện mô hình Quantile với ba seed,
thực hiện hai ablation, đo khoảng tin cậy 95%,
phân tích ít nhất 20 lỗi thực tế và viết Model Card.
Checkpoint được lưu cùng SHA256 để kiểm tra khả năng tái lập.

## 2. Tổng hợp tiến độ

| Giai đoạn | Nội dung | Trạng thái |
|---|---|---|
| GD1 | Dữ liệu, feature pipeline, temporal split | Hoàn thành pilot |
| GD2 | Hai baseline thống kê | Hoàn thành pilot |
| GD3 | Quantile 3 seed và checkpoint | Hoàn thành pilot |
| GD4 | Hai ablation thay thế | Hoàn thành pilot |
| GD5 | Khoảng tin cậy 95% | Hoàn thành chẩn đoán |
| GD6 | 20 lỗi thực tế | Hoàn thành pilot |
| GD7 | Model Card | Đã tạo |

## 3. Dữ liệu đầu vào

- 13 file raw CSV/XLSX được kiểm tra tại GD1.
- 20 account proxy ứng viên, chưa xác minh độc lập.
- 52.008 dòng ma trận trước final test.
- 72/110 features sử dụng được.
- 481 dòng validation chung trên từng target.
- 15 account proxy có mẫu chấm điểm.
- 25 nhóm fold-step được chấm, 11 nhóm abstain.
- Ba seed 42, 102, 2026 cho dự báo giống hệt nhau.

### Phân bố validation

| fold | validation_rows | share_percent |
| --- | --- | --- |
| FOLD_1 | 448 | 93.1393 |
| FOLD_2 | 26 | 5.4054 |
| FOLD_3 | 7 | 1.4553 |

## 4. Kết quả baseline và MAIN72

| method | target | n_scored | WAPE (%) | mae | mase | Coverage80 (%) |
| --- | --- | --- | --- | --- | --- | --- |
| PILOT_B1 | y_inflow | 481 | 108.7828 | 9134.6983 | 2.4084 | 85.7843 |
| PILOT_B1 | y_outflow | 481 | 94.6540 | 6974.0615 | 0.8340 | 80.3922 |
| PILOT_B2_MEAN4 | y_inflow | 481 | 130.3030 | 10941.7919 | 3.5057 | 88.7255 |
| PILOT_B2_MEAN4 | y_outflow | 481 | 105.3405 | 7761.4424 | 0.9651 | 70.0980 |
| PILOT_MAIN72 | y_inflow | 481 | 90.1334 | 7568.6793 | 2.0300 | 80.4574 |
| PILOT_MAIN72 | y_outflow | 481 | 72.5421 | 5344.8681 | 0.6385 | 56.9647 |

B1 Seasonal Naive là baseline tốt hơn Mean4.
MAIN72 có WAPE thấp hơn cả hai baseline với Inflow
và Outflow trên tập validation pilot.

MAIN72 cải thiện khoảng 17,14% WAPE Inflow và
23,36% WAPE Outflow so với B1.

Coverage80 Inflow đạt khoảng 80,46%.
Coverage80 Outflow chỉ đạt khoảng 56,96%,
thấp hơn mức tối thiểu dự thảo 70%.

Các ngưỡng đánh giá này chưa phải ngưỡng chính thức được duyệt.

## 5. Hai thử nghiệm ablation pilot

| experiment | target | reference | candidate | relative_improvement_percent | wape_reduction_percentage_points |
| --- | --- | --- | --- | --- | --- |
| GD4_REMOVE_ROLLING | y_inflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 3.2221 | 3.0009 |
| GD4_REMOVE_ROLLING | y_outflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 1.8628 | 1.3769 |
| GD4_DIRECT_NET | y_net | PILOT_MAIN72_NET_POINT | PILOT_ABL2_DIRECT_NET_POINT | 1.4047 | 1.2626 |

ABL1 loại bỏ 48 rolling features, từ 72 còn 24.
ABL2 so sánh Direct Net với hiệu P50 dòng tiền vào và ra
ở mức dự báo điểm.

Không được xem hai thử nghiệm thay thế là ablation AR/AP
và MAIN 110 features chính thức.

## 6. Khoảng tin cậy 95%

| block_weeks | target | reference | candidate | estimate | ci95_low | ci95_high | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 4 | y_inflow | PILOT_B1 | PILOT_MAIN72 | 17.1436 | -8.8933 | 35.8101 | EXPLORATORY_CI |
| 4 | y_inflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 30.8278 | 8.3865 | 45.4265 | EXPLORATORY_CI |
| 4 | y_outflow | PILOT_B1 | PILOT_MAIN72 | 23.3608 | 6.8545 | 38.6668 | EXPLORATORY_CI |
| 4 | y_outflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 31.1356 | 6.5388 | 51.1098 | EXPLORATORY_CI |
| 4 | y_inflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 3.2221 | -2.8261 | 6.9118 | EXPLORATORY_CI |
| 4 | y_outflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 1.8628 | -7.7812 | 7.0304 | EXPLORATORY_CI |
| 4 | y_net | PILOT_MAIN72_NET_POINT | PILOT_ABL2_DIRECT_NET_POINT | 1.4047 | -5.9250 | 22.1073 | EXPLORATORY_CI |

| status | rows |
| --- | --- |
| EXPLORATORY_CI | 167 |
| NOT_EVALUABLE_SPARSE | 56 |
| UNSTABLE_REPLICATES | 1 |

2.000 bootstrap replicate cho mỗi độ dài khối.
Khối chính 4 tuần, kiểm tra độ nhạy với 6 tuần.
Đây là các lựa chọn pilot chưa được phê duyệt chính thức.

Các CI ablation chứa 0 nên chưa đủ căn cứ kết luận
lợi ích chắc chắn. Ba seed giống nhau chỉ được dùng một lần.

## 7. Phân tích lỗi

| target | direction | interval_position | observed_pattern | case_count |
| --- | --- | --- | --- | --- |
| y_inflow | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 | 10 |
| y_outflow | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 | 10 |

20 lỗi lớn thực tế được chọn, gồm 10 Inflow và 10 Outflow.
Cả 20 ca đều underforecast, actual vượt P90 và vượt
hai lần trung bình bốn tuần lịch sử.

Mẫu được chọn theo sai số lớn, không đại diện toàn bộ dữ liệu.

## 8. Model Card

Model Card ghi nhận cấu hình, dữ liệu, hiệu năng,
baseline, ablation, uncertainty, lỗi thực tế,
giới hạn và khả năng tái lập.

Không sử dụng pilot làm mô hình ERP production.

## 9. Checkpoint và minh chứng

- MAIN72: 450 checkpoint.
- ABL1: 450 checkpoint.
- Direct Net: 225 checkpoint.
- Tổng: 1125 checkpoint kèm SHA256.
- GD5-GD7 không huấn luyện lại mô hình.
- Bảo toàn dữ liệu, kết quả GD1-GD4 và final test.

## 10. Kế hoạch nộp GitHub

Chỉ chọn code, config và minh chứng tổng hợp GD1-GD4
trong đợt nộp đầu. Giữ GD5-GD7 và báo cáo tổng quan
này ở local.

Không push raw data, ma trận feature/label, predictions,
checkpoint, môi trường ảo hoặc file của thành viên khác.

## 11. Kết luận

Đã hoàn thành các nhóm công việc kỹ thuật của cả bảy
giai đoạn trong phạm vi Exploratory Pilot B.

Outflow coverage, nguồn AR/AP và balance, tính độc lập,
đơn vị tiền tệ, provenance, holdout và G0/G1
vẫn là các hạn chế hoặc điều kiện cần xác minh.

Không khẳng định mô hình chính thức đã nghiệm thu.
