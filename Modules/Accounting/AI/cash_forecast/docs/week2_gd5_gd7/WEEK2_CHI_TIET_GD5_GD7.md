# ACC-AI-02 - BÁO CÁO CHI TIẾT GD5-GD7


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


## 1. Phạm vi và nguồn thực nghiệm

Sử dụng kết quả GD1-GD4 của run `20261231T034318020623Z`.

Không huấn luyện lại mô hình.
Không sửa 1.125 checkpoint đã lưu.
Không đánh giá final test.

Ba seed đã cho dự báo giống nhau,
nên GD5 sử dụng seed 42 một lần.

Có 481 dòng validation trên mỗi target
và 15 account proxy được chấm điểm.

| fold | n_scored |
| --- | --- |
| FOLD_1 | 448 |
| FOLD_2 | 26 |
| FOLD_3 | 7 |

## 2. GD5 - Khoảng tin cậy 95%

### 2.1. Cấu hình bootstrap

| Thông số | Giá trị |
|---|---|
| Phương pháp | Paired account proxy and origin-time-block |
| Replicates mỗi độ dài khối | 2000 |
| Primary block | 4 tuần |
| Sensitivity block | 6 tuần |
| Bootstrap seed cơ sở | 20261231 |
| Confidence | 95% |
| Tối thiểu số dòng | 20 |
| Tối thiểu account proxy | 3 |
| Tối thiểu khối có dữ liệu | 2 |
| Tối thiểu replicate hợp lệ | 1800 |
| Model seed được sử dụng | 42 |

Các account proxy được lấy mẫu lại có hoàn lại.
Các khối origin trong từng fold được lấy mẫu lại
đồng nhất cho các phương pháp so sánh.

Khoảng 95% sử dụng percentile 2,5% và 97,5%.
Không coi P10-P90 là khoảng tin cậy 95%.

Độ dài khối và các ngưỡng support là quyết định pilot,
chưa phải giao thức R21 được duyệt.

### 2.2. Kết quả khối 4 tuần và 6 tuần

| block_weeks | target | reference | candidate | estimate | ci95_low | ci95_high | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 4 | y_inflow | PILOT_B1 | PILOT_MAIN72 | 17.1436 | -8.8933 | 35.8101 | EXPLORATORY_CI |
| 4 | y_inflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 30.8278 | 8.3865 | 45.4265 | EXPLORATORY_CI |
| 4 | y_outflow | PILOT_B1 | PILOT_MAIN72 | 23.3608 | 6.8545 | 38.6668 | EXPLORATORY_CI |
| 4 | y_outflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 31.1356 | 6.5388 | 51.1098 | EXPLORATORY_CI |
| 4 | y_inflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 3.2221 | -2.8261 | 6.9118 | EXPLORATORY_CI |
| 4 | y_outflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 1.8628 | -7.7812 | 7.0304 | EXPLORATORY_CI |
| 4 | y_net | PILOT_MAIN72_NET_POINT | PILOT_ABL2_DIRECT_NET_POINT | 1.4047 | -5.9250 | 22.1073 | EXPLORATORY_CI |
| 6 | y_inflow | PILOT_B1 | PILOT_MAIN72 | 17.1436 | -24.1188 | 33.0166 | EXPLORATORY_CI |
| 6 | y_inflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 30.8278 | -2.9829 | 44.6712 | EXPLORATORY_CI |
| 6 | y_outflow | PILOT_B1 | PILOT_MAIN72 | 23.3608 | 11.3108 | 41.9694 | EXPLORATORY_CI |
| 6 | y_outflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 31.1356 | 3.2478 | 48.9326 | EXPLORATORY_CI |
| 6 | y_inflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 3.2221 | -7.0568 | 6.6762 | EXPLORATORY_CI |
| 6 | y_outflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 1.8628 | -2.0713 | 10.1897 | EXPLORATORY_CI |
| 6 | y_net | PILOT_MAIN72_NET_POINT | PILOT_ABL2_DIRECT_NET_POINT | 1.4047 | -3.9964 | 16.1286 | EXPLORATORY_CI |

Các bảng trên chứa kết quả thực tế được đọc từ CSV,
không tự tạo giá trị bootstrap.

### 2.3. CI cho Coverage80 của MAIN72

| block_weeks | target | estimate | ci95_low | ci95_high | status |
| --- | --- | --- | --- | --- | --- |
| 4 | y_inflow | 80.4574 | 66.6667 | 89.6349 | EXPLORATORY_CI |
| 4 | y_outflow | 56.9647 | 47.2788 | 69.2333 | EXPLORATORY_CI |
| 6 | y_inflow | 80.4574 | 66.6667 | 89.4155 | EXPLORATORY_CI |
| 6 | y_outflow | 56.9647 | 47.3363 | 71.2876 | EXPLORATORY_CI |

### 2.4. Trạng thái các dòng bootstrap

| status | rows |
| --- | --- |
| EXPLORATORY_CI | 167 |
| NOT_EVALUABLE_SPARSE | 56 |
| UNSTABLE_REPLICATES | 1 |

Các lát thưa hoặc replicate không đủ ổn định được báo NA,
không gán 0 hoặc tạo khoảng giả.

### 2.5. Nhận xét

MAIN72 Inflow so với B1 có CI chứa 0,
nên chưa chắc chắn về lợi thế.

MAIN72 Outflow so với B1 và cả hai target so với Mean4
có CI chính hoàn toàn dương, nhưng không khẳng định đã
chứng minh cải thiện ít nhất 10% ở mức CI 95%.

Hai ablation có cải thiện điểm nhưng CI chứa 0.

Các kết luận có điều kiện trên validation và mô hình
đã fit. Ba fold mất cân đối và chuỗi có thể phụ thuộc.
Không công bố là kết luận thống kê chính thức.

## 3. GD6 - Phân tích 20 lỗi dự báo thật

### 3.1. Phương pháp lựa chọn

Chọn 10 lỗi Inflow và 10 lỗi Outflow từ MAIN72.
Xếp theo sai số tuyệt đối lớn, ưu tiên origin khác nhau,
không lặp cùng fold-sample.

Dữ liệu thực tế của mỗi case bao gồm actual, P10/P50/P90,
sai số, baseline B1 và rolling mean bốn tuần.

Account ID, ngày và số tiền chi tiết chỉ lưu ngoài repo.

| target | cases |
| --- | --- |
| y_inflow | 10 |
| y_outflow | 10 |

### 3.2. Tổng hợp nhóm lỗi

| target | direction | interval_position | observed_pattern | case_count |
| --- | --- | --- | --- | --- |
| y_inflow | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 | 10 |
| y_outflow | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 | 10 |

20 ca lỗi lớn được chọn đều underforecast,
actual vượt P90 và vượt 2 lần mean4.

Kết quả gợi ý mô hình khó nhận diện biến động đột biến.
Đây là dấu hiệu quan sát, không phải nguyên nhân nhân quả
đã được xác minh.

### 3.3. Danh sách 20 case rút gọn

| case_id | target | fold | step | direction | interval_position | observed_pattern |
| --- | --- | --- | --- | --- | --- | --- |
| E01 | y_inflow | FOLD_2 | 8 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E02 | y_inflow | FOLD_1 | 5 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E03 | y_inflow | FOLD_1 | 11 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E04 | y_inflow | FOLD_1 | 9 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E05 | y_inflow | FOLD_1 | 5 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E06 | y_inflow | FOLD_1 | 7 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E07 | y_inflow | FOLD_1 | 3 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E08 | y_inflow | FOLD_1 | 9 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E09 | y_inflow | FOLD_1 | 4 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E10 | y_inflow | FOLD_1 | 1 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E11 | y_outflow | FOLD_1 | 4 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E12 | y_outflow | FOLD_1 | 6 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E13 | y_outflow | FOLD_1 | 5 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E14 | y_outflow | FOLD_1 | 3 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E15 | y_outflow | FOLD_1 | 7 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E16 | y_outflow | FOLD_1 | 9 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E17 | y_outflow | FOLD_1 | 7 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E18 | y_outflow | FOLD_1 | 6 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E19 | y_outflow | FOLD_1 | 2 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |
| E20 | y_outflow | FOLD_1 | 6 | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 |

### 3.4. Hướng cải thiện

- Kiểm tra các giao dịch tăng đột biến.
- Kiểm tra completeness và point-in-time của lịch sử.
- Xem xét thêm AR/AP đã xác minh.
- Nghiên cứu hiệu chỉnh P10-P90 trên calibration phù hợp.
- Bổ sung dữ liệu validation hợp lệ.
- Không tuning trên final test.

20 ca được chọn theo lỗi lớn không đại diện cho
toàn bộ 481 dòng, không chứng minh MC dự báo thấp ở mọi mẫu.

Không khẳng định đã hoàn thành năm nhóm hard-case R24
chính thức của Tuần 1.

## 4. GD7 - Model Card

# GD7 - Model Card: ACC-AI-02 Cash Forecast Pilot B

## 1. Model and intended use

LightGBM quantile regression P10/P50/P90 on Berka account proxies.

Academic validation-only weekly cash-flow experiment.
Not an approved ERP production model, treasury decision tool or official 110-feature MAIN.

Source run: 20261231T034318020623Z.
Fixed seeds: [42, 102, 2026].
Training rounds: 100.

Actual saved checkpoints: 1125 across MAIN72, rolling ablation and direct net.
All checkpoint SHA256 hashes verified.

Checkpoint list: source run checkpoint_hashes.csv.
Model binaries remain local.

## 2. Data and evaluation

481 common weekly-step rows per target.
15 scored account proxies out of 20 candidates.

Validation rows by fold: {'FOLD_1': np.int64(448), 'FOLD_2': np.int64(26), 'FOLD_3': np.int64(7)}.
Scored fold-step groups: 25.
Abstained groups: 11.

No verified independent business entities, point-in-time invoice history, external balances or currency.

No final holdout evaluation.

72 of 110 features:
- 14 lag features.
- 48 rolling features.
- 4 missingness features.
- 6 calendar features.

The other 38 features remain unavailable.

Data-use permission was user-confirmed, not independently verified.
Official G0/G1 pending.

## 3. Model performance

| Target | WAPE % | MAE | MASE | Coverage80 % |
|---|---:|---:|---:|---:|
| y_inflow | 90.13 | 7568.68 | 2.03 | 80.46 |
| y_outflow | 72.54 | 5344.87 | 0.64 | 56.96 |

## 4. Baselines and ablation

B1 Seasonal Naive and Mean4 substitute compared on common validation rows.

Original AR/AP B2 not evaluated.

ABL1 removes 48 rolling features, not AR/AP.

ABL2 compares direct signed net to the difference of gross P50s as point forecasts only.

## 5. Uncertainty

See GD5_CONFIDENCE_INTERVAL.md and confidence_intervals95.csv for conditional 95% validation diagnostics.

Three identical seed predictions do not provide independent samples.

Outflow coverage is below the draft 70% minimum.

## 6. Error analysis and restrictions

20 observed validation errors reviewed in GD6.
Case-level monetary data remains local.

No cumulative horizon quantile aggregation, coherent net interval, ending-balance forecast or official G1 approval.

Require verified AR/AP and balances, approved split and block policy, and an untouched holdout before deployment or official claims.

## 7. Reproducibility

See source run_manifest.json, quality_review_manifest.json, checkpoint_hashes.csv, and this phase run_manifest.json.

No retrospective tuning or modification to original model checkpoints was performed.


## 5. Báo cáo GD5 gốc

# GD5 - Exploratory 95% confidence intervals

Paired account-proxy and origin-time-block bootstrap;
2,000 replicates per block length.

Resample eligible account proxies globally and non-overlapping 4-week blocks within each fixed validation fold; 6-week sensitivity.

One model seed only because all three matched exactly.
Percentile interval: 2.5% and 97.5%.

No final test, no refitting; fixed validation-selected baseline.
No independence or formal coverage guarantee.

Draft R21 block policy remains unapproved.
Overlapping horizons and three imbalanced folds limit inference.

Sparse or unstable slices abstain.
20 rows, 3 proxies, 2 occupied blocks and 90% valid draws are local diagnostic rules.

| Target | Reference | Candidate | Relative WAPE improvement % | 95% interval | Status |
|---|---|---|---:|---|---|
| y_inflow | PILOT_B1 | PILOT_MAIN72 | 17.14 | [-8.89, 35.81] | EXPLORATORY_CI |
| y_inflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 30.83 | [8.39, 45.43] | EXPLORATORY_CI |
| y_outflow | PILOT_B1 | PILOT_MAIN72 | 23.36 | [6.85, 38.67] | EXPLORATORY_CI |
| y_outflow | PILOT_B2_MEAN4 | PILOT_MAIN72 | 31.14 | [6.54, 51.11] | EXPLORATORY_CI |
| y_inflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 3.22 | [-2.83, 6.91] | EXPLORATORY_CI |
| y_outflow | PILOT_ABL1_NO_ROLLING | PILOT_MAIN72 | 1.86 | [-7.78, 7.03] | EXPLORATORY_CI |
| y_net | PILOT_MAIN72_NET_POINT | PILOT_ABL2_DIRECT_NET_POINT | 1.40 | [-5.93, 22.11] | EXPLORATORY_CI |

Intervals describe fixed-model validation performance, not a formal G1 or deployment decision.

P10-P90 are 80% prediction intervals, not 95% confidence intervals.
Weekly steps 4/8/12 are not cumulative horizons.


## 6. Báo cáo GD6 gốc

# GD6 - Analysis of 20 actual validation errors

Ten large absolute errors per gross-flow target;
distinct account/origin pairs preferred.

Real validation errors selected diagnostically, not a representative random sample.

Detailed monetary amounts, dates and account IDs stay outside LTW in error_cases_real_private.csv.

Observed patterns are not established causal explanations.
Original AR/AP, balance and five hard-case requirements remain unverified.

| Target | Direction | Interval position | Observable pattern | Cases |
|---|---|---|---|---:|
| y_inflow | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 | 10 |
| y_outflow | UNDERFORECAST | ABOVE_P90 | ACTUAL_ABOVE_2X_MEAN4 | 10 |

Review source completeness, past-only history, extreme value effects and historical AR/AP if approved.

Do not tune on the reserved final test.
No rows imputed or fabricated.


## 7. Minh chứng GD5-GD7

- `scripts/week2_gd5_gd7/run_gd5_gd7.py`
- `configs/week2_gd5_gd7/`
- `docs/week2_gd5_gd7/`
- `reports/week2_gd5_gd7/`

Có 10 file minh chứng trong repo và một file lỗi chi tiết
ngoài repo, trước khi tạo ba báo cáo tổng hợp mới.

## 8. Kết luận

Đã thực hiện khoảng tin cậy 95%, phân tích 20 lỗi và
Model Card theo phạm vi Exploratory Pilot B.

Không đánh giá final test, không retrain và không sửa
checkpoint cũ.

Giữ toàn bộ GD5-GD7 ở local trong đợt chỉ nộp GD1-GD4.
Không khẳng định đã hoàn thành nghiệm thu mô hình chính thức.
