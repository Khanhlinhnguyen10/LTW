# ACC-AI-02 - BÁO CÁO CHI TIẾT GD1-GD4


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


## 1. Phạm vi thực nghiệm

Pilot B tiếp nối thiết kế và dữ liệu Tuần 1.
Do thiếu 38 features, chương trình dùng MAIN72,
baseline Mean4 thay thế AR/AP B2 và hai ablation thay thế.

Không tạo dữ liệu AR/AP giả hoặc sửa trạng thái G0/G1.

## 2. GD1 - Dữ liệu và feature pipeline

### 2.1. Kiểm tra dữ liệu

| item | value |
| --- | --- |
| scope | REAL_BERKA_CONDITIONAL_PILOT |
| series | 20 |
| series_104_conditional | 20 |
| minimum_conditional_weeks | 104 |
| pretest_step_rows | 52008 |
| pilot_features | 72 |
| blocked_features | 38 |
| raw_files | 13 |
| original_training_authorized | False |
| official_manifest | False |
| final_test_evaluated | False |

Các file đầu vào chính bao gồm:

- `data/raw/berka/trans.csv`
- `data/processed/weekly_cashflow_candidates.csv`
- `data/processed/weekly_balance_candidates.csv`
- `data/processed/balance_daily_reconstruction.csv`
- `data/processed/balance_transaction_reconstruction.csv`

Dữ liệu số dư được bảo toàn nhưng không được coi là
ground truth đã xác minh.

Nguồn license/provenance, AR/AP lịch sử, currency,
số dư và point-in-time vẫn cần xác minh.

### 2.2. Feature groups

| group | designed | available | missing |
| --- | --- | --- | --- |
| AR_AP_AGING | 6 | 0 | 6 |
| AR_AP_BEHAVIOR | 5 | 0 | 5 |
| AR_AP_DUE | 24 | 0 | 24 |
| BALANCE | 1 | 0 | 1 |
| CALENDAR | 6 | 6 | 0 |
| CALENDAR_EXTERNAL | 2 | 0 | 2 |
| LAG | 14 | 14 | 0 |
| MISSINGNESS | 4 | 4 | 0 |
| ROLLING | 48 | 48 | 0 |

Tổng 72 features gồm 14 lag, 48 rolling,
4 missingness và 6 calendar.

38 features chưa sử dụng: 35 AR/AP, 1 balance,
2 external calendar.

Rolling dùng dữ liệu quá khứ. Missing data không được
tự điền bằng zero.

### 2.3. Temporal split

| Fold | Train end | Validation start | Validation end |
|---|---|---|---|
| FOLD_1 | 1998-01-25 | 1998-01-26 | 1998-04-19 |
| FOLD_2 | 1998-04-19 | 1998-04-20 | 1998-07-12 |
| FOLD_3 | 1998-07-12 | 1998-07-13 | 1998-10-04 |
| FINAL_TEST (excluded) | 1998-10-04 | 1998-10-05 | 1998-12-27 |

| fold | role | rows | target_ok | history12_target |
| --- | --- | --- | --- | --- |
| FOLD_1 | TRAIN | 44688 | 38174 | 4831 |
| FOLD_1 | VALIDATION | 1560 | 1313 | 448 |
| FOLD_2 | TRAIN | 47568 | 40634 | 5464 |
| FOLD_2 | VALIDATION | 1560 | 1190 | 26 |
| FOLD_3 | TRAIN | 50448 | 42758 | 5673 |
| FOLD_3 | VALIDATION | 1560 | 1163 | 7 |

Không shuffle, không truy cập future target để huấn luyện.
Các điều kiện pilot gồm origin usable, history12_complete
và target_usable.

### 2.4. Validation support

| fold | validation_rows | share_percent |
| --- | --- | --- |
| FOLD_1 | 448 | 93.1393 |
| FOLD_2 | 26 | 5.4054 |
| FOLD_3 | 7 | 1.4553 |

Có 25 nhóm fold-step scored và 11 nhóm abstain.
FOLD_1 chiếm phần lớn mẫu.

GD1 hoàn thành chuẩn bị kỹ thuật và kiểm tra đầu vào,
chưa xác nhận G0/G1 chính thức.

## 3. GD2 - Baseline

### 3.1. Baseline B1

Seasonal Naive 52 tuần, dự phòng lặp 4 tuần nếu thiếu
tham chiếu mùa vụ. Abstain nếu không có lịch sử cần thiết.

### 3.2. Baseline B2 thay thế

Mean4 sử dụng trung bình bốn tuần đã quan sát trước origin.
Không phải B2 lịch công nợ AR/AP nguyên bản.

### 3.3. Phương pháp đánh giá

- WAPE = tổng sai số tuyệt đối / tổng trị tuyệt đối actual.
- MAE = trung bình sai số tuyệt đối.
- MASE dùng scale từ dữ liệu TRAIN.
- Pinball Loss đánh giá các phân vị P10/P50/P90.
- Coverage80 là độ bao phủ của khoảng P10-P90.
- Mẫu số bằng 0 hoặc scale không hợp lệ phải báo NA.

Các phương pháp được so sánh trên common eligible samples.

### 3.4. Kết quả

| method | target | n_scored | WAPE (%) | mae | mase | Coverage80 (%) |
| --- | --- | --- | --- | --- | --- | --- |
| PILOT_B1 | y_inflow | 481 | 108.7828 | 9134.6983 | 2.4084 | 85.7843 |
| PILOT_B1 | y_outflow | 481 | 94.6540 | 6974.0615 | 0.8340 | 80.3922 |
| PILOT_B2_MEAN4 | y_inflow | 481 | 130.3030 | 10941.7919 | 3.5057 | 88.7255 |
| PILOT_B2_MEAN4 | y_outflow | 481 | 105.3405 | 7761.4424 | 0.9651 | 70.0980 |
| PILOT_MAIN72 | y_inflow | 481 | 90.1334 | 7568.6793 | 2.0300 | 80.4574 |
| PILOT_MAIN72 | y_outflow | 481 | 72.5421 | 5344.8681 | 0.6385 | 56.9647 |

| experiment | target | reference | candidate | relative_improvement_percent | wape_reduction_percentage_points |
| --- | --- | --- | --- | --- | --- |
| GD2_BASELINE | y_inflow | PILOT_B1 | PILOT_MAIN72 | 17.1436 | 18.6493 |
| GD2_BASELINE | y_inflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 30.8278 | 40.1695 |
| GD2_BASELINE | y_outflow | PILOT_B1 | PILOT_MAIN72 | 23.3608 | 22.1119 |
| GD2_BASELINE | y_outflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 31.1356 | 32.7984 |

B1 được chọn làm baseline mạnh hơn theo WAPE validation.
MAIN72 cải thiện cả Inflow và Outflow theo ước lượng điểm.

GD2 hoàn thành hai baseline pilot,
chưa chạy được B2 AR/AP chính thức.

## 4. GD3 - LightGBM Quantile

### 4.1. Cấu hình

- Seed: [42, 102, 2026].
- Quantile: P10, P50, P90.
- Boost rounds: 100.
- Tham số: `{'learning_rate': 0.05, 'num_leaves': 15, 'max_depth': 5, 'min_data_in_leaf': 10, 'lambda_l1': 0, 'lambda_l2': 0}`.
- Train riêng theo fold, step, target, seed và quantile.
- Không sử dụng final test; không tuning lại trong audit.

Gross forecasts được xử lý không âm và bảo đảm
thứ tự quantile. Signed net được phép âm.

### 4.2. Kết quả

| method | target | n_scored | WAPE (%) | mae | mase | Coverage80 (%) |
| --- | --- | --- | --- | --- | --- | --- |
| PILOT_MAIN72 | y_inflow | 481 | 90.1334 | 7568.6793 | 2.0300 | 80.4574 |
| PILOT_MAIN72 | y_outflow | 481 | 72.5421 | 5344.8681 | 0.6385 | 56.9647 |

### 4.3. Độ ổn định seed

| method | target | seeds | mean_wape | std_wape | identical_predictions | max_absolute_prediction_difference |
| --- | --- | --- | --- | --- | --- | --- |
| PILOT_ABL1_NO_ROLLING | y_inflow | 3 | 0.9313 | 0.0000 | True | 0.0000 |
| PILOT_ABL1_NO_ROLLING | y_outflow | 3 | 0.7392 | 0.0000 | True | 0.0000 |
| PILOT_ABL2_DIRECT_NET_POINT | y_net | 3 | 0.8863 | 0.0000 | True | 0.0000 |
| PILOT_MAIN72 | y_inflow | 3 | 0.9013 | 0.0000 | True | 0.0000 |
| PILOT_MAIN72 | y_outflow | 3 | 0.7254 | 0.0000 | True | 0.0000 |
| PILOT_MAIN72_NET_POINT | y_net | 3 | 0.8989 | 0.0000 | True | 0.0000 |

Ba seed tạo dự báo giống hệt nhau trên các mẫu được audit.
Không coi ba seed là ba nguồn quan sát độc lập.

### 4.4. Đối chiếu ngưỡng dự thảo

| target | seed | criterion | reference | value | minimum | maximum | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| y_inflow | 42 | RELATIVE_WAPE_IMPROVEMENT | PILOT_B1 | 0.1714 | 0.1000 | NA | MEETS_DRAFT_THRESHOLD |
| y_inflow | 42 | COVERAGE80 | P10_P90 | 0.8046 | 0.7000 | 0.9000 | MEETS_DRAFT_THRESHOLD |
| y_outflow | 42 | RELATIVE_WAPE_IMPROVEMENT | PILOT_B1 | 0.2336 | 0.1000 | NA | MEETS_DRAFT_THRESHOLD |
| y_outflow | 42 | COVERAGE80 | P10_P90 | 0.5696 | 0.7000 | 0.9000 | OUTSIDE_DRAFT_THRESHOLD |

Mức cải thiện WAPE tương đối tối thiểu đề xuất:
10%.

Coverage tối thiểu - tối đa đề xuất:
70% -
90%.

Outflow coverage chưa đạt.
Cần ghi nhận giới hạn, không sửa kết quả để đạt ngưỡng.

## 5. GD4 - Ablation

### 5.1. ABL1 - Remove Rolling Features

Loại bỏ 48 rolling features,
giảm từ 72 xuống 24 features.

| method | target | n_scored | WAPE (%) | mae | mase | Coverage80 (%) |
| --- | --- | --- | --- | --- | --- | --- |
| PILOT_ABL1_NO_ROLLING | y_inflow | 481 | 93.1343 | 7820.6689 | 2.0481 | 80.6653 |
| PILOT_ABL1_NO_ROLLING | y_outflow | 481 | 73.9190 | 5446.3208 | 0.6666 | 58.6279 |
| PILOT_MAIN72 | y_inflow | 481 | 90.1334 | 7568.6793 | 2.0300 | 80.4574 |
| PILOT_MAIN72 | y_outflow | 481 | 72.5421 | 5344.8681 | 0.6385 | 56.9647 |

| experiment | target | reference | candidate | relative_improvement_percent | wape_reduction_percentage_points |
| --- | --- | --- | --- | --- | --- |
| GD4_REMOVE_ROLLING | y_inflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 3.2221 | 3.0009 |
| GD4_REMOVE_ROLLING | y_outflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 1.8628 | 1.3769 |

MAIN72 có WAPE thấp hơn ABL1 ở cả hai target.
Kết quả là so sánh điểm trên validation hiện tại.

Không phải ablation bỏ AR/AP trong thiết kế gốc.

### 5.2. ABL2 - Direct Net Point

Actual Net bằng Inflow trừ Outflow.

So sánh P50 của mô hình Direct Net với điểm dự báo
P50 Inflow trừ P50 Outflow.

| method | target | n_scored | WAPE (%) | mae | mase | Coverage80 (%) |
| --- | --- | --- | --- | --- | --- | --- |
| PILOT_ABL2_DIRECT_NET_POINT | y_net | 481 | 88.6251 | 8802.6798 | 0.7404 | NA |
| PILOT_MAIN72_NET_POINT | y_net | 481 | 89.8877 | 8928.0895 | 0.7704 | NA |

| experiment | target | reference | candidate | relative_improvement_percent | wape_reduction_percentage_points |
| --- | --- | --- | --- | --- | --- |
| GD4_DIRECT_NET | y_net | PILOT_MAIN72_NET_POINT | PILOT_ABL2_DIRECT_NET_POINT | 1.4047 | 1.2626 |

Direct Net có WAPE thấp hơn tham chiếu Net.
Không khẳng định hiệu hai P50 là phân vị ròng chính xác,
không suy ra khoảng dự báo Net từ hai phân vị biên.

## 6. Checkpoint và kiểm tra toàn vẹn

| Model | Checkpoint |
|---|---:|
| MAIN72 | 450 |
| ABL1 | 450 |
| ABL2 | 225 |
| Tổng cộng | 1125 |

- Evidence SHA256: verified.
- Checkpoint SHA256: verified theo log thực nghiệm.
- Prediction SHA256: verified theo log thực nghiệm.
- Common sample alignment: PASS.
- Final test: NOT EVALUATED.

## 7. Cấu trúc minh chứng

- `src/week2_real_v1/`
- `scripts/week2_real_v1/`
- `scripts/week2_pilot_b/`
- `configs/week2_real_v1/`
- `docs/week2_real_v1/`
- `reports/week2_real_v1/`

Dataset, feature matrix, target matrix và predictions chi tiết
được giữ local. Checkpoint lưu riêng ngoài repository.

## 8. Hạn chế và kết luận

GD1-GD4 đã hoàn thành kỹ thuật theo Exploratory Pilot B.

MAIN72 tốt hơn hai baseline về WAPE trên mẫu chung.
Outflow coverage chưa đáp ứng ngưỡng đề xuất.
Các fold có số mẫu rất mất cân đối.

Quyền sử dụng dữ liệu do TV5 xác nhận,
chưa được kiểm chứng độc lập.
Thiếu AR/AP, balance, point-in-time, currency và
approval chính thức G0/G1.

Không khẳng định đã hoàn thành MAIN 110 features,
AR/AP B2 hoặc nghiệm thu production.
