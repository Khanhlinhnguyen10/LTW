# ACC-AI-01 — Bank Reconciliation Ranking

**Accounting | Thành viên 4 | Tuần 2 | G0 PENDING, G1 NOT_COMPLETED**

Chuẩn bị dữ liệu và khảo sát tính khả thi cho ACC-FR-06 → ACC-MF-06 → ACC-AC-06.

Tuần 2 tập trung mở rộng candidate pool MoteML, kiểm tra tham chiếu lịch sử, nhãn dự thảo, hard negatives, group split và data leakage. Chưa huấn luyện mô hình, chưa chạy baseline chính thức, chưa tích hợp ACC-MF-04.

## 1. Hồ sơ

- [Báo cáo tuần 1](reports/TV4_week1_report.md)
- [Báo cáo tuần 2](reports/TV4_week2_report.md)
- [Schema và nguồn dữ liệu](data_schema_and_sources.md)
- [Kế hoạch thực nghiệm](experiment_protocol.md)
- [Hướng dẫn gán nhãn](labeling_guidelines.md)
- [Manifest hiện hành](../data/manifest_bank_reconciliation.json)

## 2. Môi trường và dữ liệu

Môi trường khảo sát:

| Thành phần | Phiên bản |
|---|---|
| Hệ điều hành | Windows |
| Python | 3.13.5 |
| pandas | 3.1.2 |
| NumPy | 2.5.5 |
| Matplotlib | 3.11.2 |

Sử dụng môi trường ảo Python riêng (.venv-tv4), không đưa môi trường ảo vào Git.

Hai nguồn dữ liệu khảo sát:

- BenchRec Cash v1.0.
- MoteML Match Payment Benchmark — Baton Rouge và Urbana.

Dữ liệu phục vụ xử lý được lưu trong thư mục datasets riêng ngoài repository. Tuần 2 sử dụng bản sao datasets_week2 để bảo toàn snapshot tuần 1.

Nhánh cá nhân hiện có 11 CSV gốc đã lưu từ tuần 1. Không bổ sung dữ liệu thô, dữ liệu trung gian, nhãn hoặc split IDs vào GitHub khi chưa xác nhận quyền sử dụng phù hợp.

Xem tài liệu schema và nguồn dữ liệu để biết cấu trúc, nguồn gốc và giới hạn sử dụng.

## 3. Kiểm tra manifest

Chạy từ thư mục gốc repository bằng PowerShell:

```powershell
$s = "Modules/Accounting/AI/bank_reconciliation/scripts"
$d = Read-Host "Nhap duong dan thu muc datasets_week2"
$m = "Modules/Accounting/AI/data/manifest_bank_reconciliation.json"

python -B "$s/build_dataset_manifest.py" --data-root $d --output $m --verify-only
```

Kết quả snapshot v0.6 đã xác minh:

| Hạng mục | Số file |
|---|---:|
| BenchRec | 43 |
| MoteML | 80 |
| Baltimore | 15 |
| Assessment reports | 19 |
| Tổng cộng | 157 |
| Checksum hợp lệ | 157/157 |

Manifest lưu metadata và SHA256 của các file minh chứng, không chứa toàn bộ dataset.

Lệnh verify-only chỉ kiểm tra snapshot hiện có, không tạo lại manifest hoặc sửa dữ liệu.

## 4. Quy trình khảo sát tuần 1

Các lệnh dưới đây được giữ lại để tái lập quy trình khảo sát tuần 1 với phiên bản script và snapshot tuần 1 tương ứng. Sử dụng bản sao dữ liệu tương ứng, không ghi đè snapshot đã xác minh.

```powershell
python -B "$s/inspect_datasets.py" inspect_benchrec --data-root $d
python -B "$s/inspect_datasets.py" analyze_benchrec --data-root $d
python -B "$s/inspect_datasets.py" inspect_moteml --data-root $d
python -B "$s/inspect_datasets.py" inspect_allocation_structure --data-root $d

python -B "$s/validate_labels.py" validate_benchrec_labels --data-root $d
python -B "$s/validate_labels.py" validate_moteml_labels --data-root $d

python -B "$s/clean_datasets.py" clean_benchrec --data-root $d
python -B "$s/clean_datasets.py" clean_moteml --data-root $d

python -B "$s/transform_datasets.py" transform_benchrec --data-root $d
python -B "$s/transform_datasets.py" transform_moteml --data-root $d

python -B "$s/prepare_contexts.py" assess_data_feasibility --data-root $d

python -B "$s/analyze_references.py" classify_ground_truth --data-root $d
python -B "$s/analyze_references.py" decode_benchrec_allocations --data-root $d

python -B "$s/validate_business_rules.py" validate_benchrec_business_rules --data-root $d
python -B "$s/validate_business_rules.py" diagnose_benchrec_amounts --data-root $d
python -B "$s/validate_business_rules.py" validate_benchrec_business_rules_v2 --data-root $d

python -B "$s/prepare_contexts.py" prepare_benchrec_contexts --sample-size 1000 --seed 42 --data-root $d

python -B "$s/generate_candidates.py" generate_benchrec_candidates --window-days 30 --max-single 20 --group-pool-size 20 --max-group 10 --data-root $d

python -B "$s/audit_candidates.py" audit_candidate_coverage --hard-amount-ratio 0.01 --hard-date-days 3 --data-root $d
python -B "$s/audit_candidates.py" diagnose_group_candidate_misses --data-root $d

python -B "$s/generate_candidates.py" generate_benchrec_candidates_v2 --window-days 30 --max-single 20 --group-pool-size 20 --max-group 10 --data-root $d

python -B "$s/audit_candidates.py" audit_candidate_coverage_v2 --hard-amount-ratio 0.01 --hard-date-days 3 --data-root $d

python -B "$s/prepare_group_split.py" prepare_group_split --data-root $d
python -B "$s/prepare_group_split.py" audit_benchrec_split_groups --data-root $d
python -B "$s/prepare_group_split.py" prepare_benchrec_group_split --seed 42 --data-root $d

python -B "$s/audit_dataset_requirements.py" --data-root $d
```

Audit hard cases được thực hiện trong quy trình tuần 2 do script hiện tại đã bổ sung phần kiểm tra MoteML.

## 5. Quy trình chuẩn bị dữ liệu tuần 2

Sử dụng bản sao snapshot tuần 1 đã xác minh. Chạy từng bước và kiểm tra kết quả trước khi chuyển sang bước tiếp theo.

### 5.1. Kiểm tra lịch sử thanh toán

```powershell
python -B "$s/validate_labels.py" audit_moteml_history --data-root $d
```

Kiểm tra ID, ngày, số tiền, nhóm hóa đơn, tham chiếu nhà cung cấp và việc sử dụng lại hóa đơn.

### 5.2. Chuẩn bị context và candidate pool

```powershell
python -B "$s/prepare_contexts.py" prepare_moteml_contexts --data-root $d

python -B "$s/generate_candidates.py" generate_moteml_candidates --data-root $d
```

Candidate generation sử dụng cấu hình khảo sát:

| Tham số | Giá trị |
|---|---:|
| Date window | 90 ngày |
| Maximum single candidates | 20 |
| Group search pool | 12 |
| Maximum group candidates | 10 |
| Group sizes | 2–5 |

Không sử dụng answer key để sinh candidate. Số tiền hóa đơn là recorded amount, chưa phải open balance đã xác minh.

### 5.3. Kiểm tra coverage và nhãn dự thảo

```powershell
python -B "$s/audit_candidates.py" audit_moteml_candidates --hard-amount-ratio 0.01 --hard-date-days 3 --data-root $d
```

Đối chiếu candidate pool với tham chiếu lịch sử sau khi sinh candidate. Không xem nhãn dự thảo là ground truth chính thức.

### 5.4. Kiểm tra hard cases

```powershell
python -B "$s/audit_hard_cases.py" --data-root $d
```

Phân tích hard negatives cần review và chuẩn bị tám fixture nghiệp vụ cho các bước kiểm thử sau.

### 5.5. Kiểm tra group split và leakage

```powershell
python -B "$s/prepare_group_split.py" prepare_moteml_group_split --seed 42 --data-root $d
```

Sử dụng connected components để nhóm các context liên quan qua đối tượng và ledger IDs.

Tỷ lệ mục tiêu: train/validation/test = 70/15/15.

Kết quả strict split ban đầu bị chặn do toàn bộ context thuộc một connected component. Không sử dụng random split để thay thế.

### 5.6. Audit yêu cầu và cập nhật manifest

```powershell
python -B "$s/audit_dataset_requirements.py" --week2 --data-root $d

python -B "$s/build_dataset_manifest.py" --week2 --data-root $d --output $m

python -B "$s/build_dataset_manifest.py" --data-root $d --output $m --verify-only
```

Các lệnh mục 5.6 dùng cho giai đoạn v0.3 trên bản sao làm việc, không chạy để ghi đè manifest v0.5. Chỉ tạo manifest mới sau khi các bước xử lý và audit hoàn thành. Không ghi đè manifest của snapshot cần lưu giữ.

### 5.7. Chuẩn bị minh chứng G1 — source-first partition

Thực hiện trên bản sao làm việc của snapshot v0.3, không chạy lại trên snapshot v0.4 đã khóa checksum. Phân vùng nguồn trước khi sinh candidate; nhóm theo tên đối tượng chuẩn hóa, liên kết tham chiếu lịch sử và alias bảo thủ (dấu câu, hậu tố pháp nhân). Không thay đổi quy tắc ánh xạ invoice ID. Candidate chỉ được sinh trong cùng region và split; không đọc answer key khi sinh candidate.

```powershell
python -B "$s/prepare_group_split.py" prepare_moteml_source_split --seed 42 --data-root $d
python -B "$s/generate_candidates.py" generate_moteml_partitioned_candidates --data-root $d
python -B "$s/audit_candidates.py" audit_moteml_partitioned_candidates --hard-amount-ratio 0.01 --hard-date-days 3 --data-root $d
python -B "$s/audit_hard_cases.py" --prepare-review --seed 42 --data-root $d
python -B "$s/prepare_group_split.py" audit_moteml_partition_leakage --data-root $d
python -B "$s/audit_dataset_requirements.py" --g1 --data-root $d
```

Cấu hình candidate giữ nguyên mục 5.2. Review queue chỉ chọn từ draft train; không resampling validation/test. Các file phân vùng, candidate, review và leakage nằm tại `MoteML/splits/week2_source_partition/` ngoài repository. Hai file G1 audit nằm tại `assessment_reports/`.

Sau khi audit thành công, sao lưu manifest v0.3 và dùng bản manifest v0.3 làm đầu vào nâng cấp (trên bản sao làm việc):

```powershell
python -B "$s/build_dataset_manifest.py" --g1 --data-root $d --output $m
python -B "$s/build_dataset_manifest.py" --data-root $d --output $m --verify-only
```

Manifest v0.4 giữ 99 file cũ và bổ sung 20 file: 5 source partition, 7 candidate/audit, 3 review, 3 extended leakage và 2 G1 audit. Bản sao phân vùng trước xử lý alias được lưu riêng, không thuộc inventory 119 file. Không chạy lại `--g1` để nâng cấp manifest đã ở v0.4 hoặc v0.5; chỉ dùng `--verify-only` để kiểm tra snapshot hiện tại.

### 5.8. Hoàn thiện minh chứng review (v0.5)

Chỉ tái lập trên bản sao làm việc của snapshot v0.4; giữ nguyên phiếu gốc và các báo cáo đã băm. Các thư mục đầu ra mới phải chưa tồn tại khi tạo lại. Dùng bản sao manifest v0.4 làm `$m` khi nâng cấp.

```powershell
python -B "$s/validate_labels.py" audit_moteml_review_evidence --data-root $d
python -B "$s/validate_labels.py" prepare_moteml_ambiguity_review --seed 42 --data-root $d
python -B "$s/validate_labels.py" prepare_moteml_independent_review --seed 42 --data-root $d
$ir = Join-Path $d "MoteML/splits/week2_source_partition/independent_review"
python -B "$s/validate_labels.py" audit_moteml_review_results --data-root $d --reviewer1 "$ir/reviewer1_template.csv" --reviewer2 "$ir/reviewer2_template.csv" --output "$ir/pending_review_audit.json"
python -B "$s/audit_dataset_requirements.py" --final-review --data-root $d
python -B "$s/build_dataset_manifest.py" --final-review --data-root $d --output $m
python -B "$s/build_dataset_manifest.py" --verify-only --data-root $d --output $m
```

Không chạy lại lệnh nâng cấp trên manifest v0.5. Khi review thật, dùng bản sao phiếu riêng và output JSON mới; không ghi đè phiếu mẫu hoặc pending audit đã xác minh.

## 6. Biểu đồ phân tích

### 6.1. Biểu đồ tuần 1

Tám biểu đồ tuần 1 được giữ nguyên làm minh chứng lịch sử.

Khi tái lập, sử dụng snapshot tuần 1, phiên bản script tương ứng và manifest v0.2.

```powershell
$f = Join-Path ([System.IO.Path]::GetTempPath()) ("bank_reconciliation_figures_" + (Get-Date -Format "yyyyMMdd_HHmmss"))

python -B "$s/plot_dataset_analysis.py" eda_bank_reconciliation --data-root $d --output-dir $f

python -B "$s/plot_dataset_analysis.py" plot_reference_distribution --data-root $d --output-dir $f

python -B "$s/plot_dataset_analysis.py" plot_week1_summary --data-root $d --manifest $m --output-dir $f
```

Trong các lệnh trên, $d và $m phải trỏ đến snapshot và manifest tuần 1.

### 6.2. Biểu đồ tuần 2

Sử dụng snapshot tuần 2 và manifest v0.3.

```powershell
$f = Join-Path ([System.IO.Path]::GetTempPath()) ("bank_reconciliation_week2_" + (Get-Date -Format "yyyyMMdd_HHmmss"))

python -B "$s/plot_dataset_analysis.py" plot_week2_summary --data-root $d --manifest $m --output-dir $f
```

Các biểu đồ tuần 2:

| Figure | Nội dung |
|---|---|
| 13 | Candidate reference coverage |
| 14 | Draft label distribution |
| 15 | Hard negative review |
| 16 | Strict group split feasibility |

![MoteML candidate coverage](reports/figures/13_moteml_candidate_coverage.png)

![MoteML strict group split](reports/figures/16_moteml_strict_group_split.png)

Các biểu đồ còn lại được lưu trong reports/figures và trình bày trong báo cáo tuần 2.

### 6.3. Biểu đồ G1 readiness

Sử dụng manifest v0.4 và snapshot tương ứng:

```powershell
$f = "Modules/Accounting/AI/bank_reconciliation/reports/figures"
python -B "$s/plot_dataset_analysis.py" plot_g1_summary --data-root $d --manifest $m --output-dir $f
```

| Figure | Nội dung |
|---|---|
| 17 | Source-first partition |
| 18 | Partitioned reference coverage |
| 19 | Review preparation |
| 20 | G1 requirement status |

![Source-first partition](reports/figures/17_moteml_source_partition.png)

![G1 requirement status](reports/figures/20_g1_requirement_status.png)

Workflow v0.4 đã chạy thành công và kiểm tra 5 checksum. Figure 17–18 giữ nguyên. Figure 19–20 được cập nhật bằng manifest v0.5:

```powershell
python -B "$s/plot_dataset_analysis.py" plot_final_review_summary --data-root $d --manifest $m --output-dir $f
```

Không cần chạy lại các biểu đồ lịch sử. Đã báo chạy workflow cuối; chưa lưu log chi tiết hoặc kiểm tra trực quan hai ảnh cuối trên máy thực tế.

## 7. Kết quả khảo sát

### 7.1. BenchRec — Tuần 1

| Chỉ số | Kết quả |
|---|---:|
| Context khảo sát | 1.000 |
| Candidate V2 | 30.000 |
| Reference coverage | 94,90% |
| Hard negative review | 2.033 |
| Verified labels | 0 |

Kết quả được giữ làm minh chứng khảo sát tuần 1, không phải kết quả đánh giá mô hình.

### 7.2. MoteML — Candidate pool ban đầu tuần 2

| Chỉ số | Kết quả |
|---|---:|
| Context khảo sát | 2.486 |
| Tham chiếu lịch sử được ánh xạ | 2.486 |
| Candidate objects | 73.612 |
| One-to-one candidates | 49.720 |
| One-to-many candidates | 23.892 |
| Context tìm thấy tham chiếu | 2.103 |
| Reference coverage | 84,59% |
| One-to-one coverage | 96,20% |
| One-to-many coverage | 51,25% |
| Reference Hit@3 | 82,50% |
| Reference Hit@5 | 83,79% |
| Exploratory reference MRR | 0,8038 |
| Hard negative review | 4.364 |
| Draft hard negative ratio | 7,57% |
| Fixture nghiệp vụ | 8 |
| Verified labels | 0 |

Reference coverage, Hit@K và MRR được tính từ candidate pool và thứ tự heuristic khảo sát, không phải kết quả mô hình đã huấn luyện.

### 7.3. Strict group split ban đầu

| Hạng mục | Kết quả |
|---|---:|
| Connected components | 1 |
| Largest component | 2.486 |
| Draft train contexts | 2.486 |
| Draft validation contexts | 0 |
| Draft test contexts | 0 |
| Leakage checks | 21 |
| Detected ID overlap | 0 |

Overlap bằng 0 không chứng minh tính độc lập khi validation và test đều rỗng.

Strict group split ban đầu chưa khả thi với candidate pool chưa phân vùng. Chưa tạo official training split hoặc official test set.

### 7.4. Source-first partition — kết quả mới nhất

| Split dự thảo | Context | Candidate |
|---|---:|---:|
| Train | 1.740 | 51.444 |
| Validation | 373 | 11.098 |
| Test | 373 | 10.973 |
| Tổng | 2.486 | 73.515 |

Có 1.112 nhóm nguồn, nhóm lớn nhất 41 context. Tỷ lệ context xấp xỉ 70/15/15. Sau khi xử lý alias bảo thủ, 12 kiểm tra overlap nguồn và 3 kiểm tra overlap candidate ledger đều không phát hiện overlap ID. Đây là split khảo sát, không phải official split; tham chiếu lịch sử được sử dụng để nhóm nguồn.

| Chỉ số | Kết quả |
|---|---:|
| Single candidates | 49.720 |
| Group candidates | 23.795 |
| Context tìm thấy tham chiếu | 2.113/2.486 |
| Reference coverage | 85,00% |
| One-to-one coverage | 1.774/1.844 (96,20%) |
| One-to-many coverage | 339/642 (52,80%) |
| Reference Hit@3 | 82,90% |
| Reference Hit@5 | 84,19% |
| Exploratory reference MRR | 0,8076 |
| Historical positive candidates | 2.113 |
| Negative review candidates | 55.026 |
| Hard negative review candidates | 2.644 |
| Unknown partial reference | 2.624 |
| Unknown reference not in pool | 11.108 |

Các chỉ số trên chỉ phản ánh tham chiếu lịch sử và heuristic, không phải kết quả baseline hoặc model. Có 373 context chưa tìm thấy tham chiếu trong pool; không coi chúng là no-match. Có 32 ledger recorded amount âm bị loại khỏi candidate generation; 18 context tham chiếu ledger âm chưa tìm thấy nhóm tương ứng.

### 7.5. Review preparation ban đầu và extended leakage

| Hạng mục | Kết quả |
|---|---:|
| Review pairs (draft train) | 5.000 |
| Context trong review queue | 1.470 |
| Historical positive | 1.462 |
| Hard negative review | 1.500 |
| Negative review | 2.038 |
| Hard negative dự kiến trong số negative được chọn | 42,3968% |
| Hard negative trong toàn bộ negative review pool | 4,5847% |
| Verified labels | 0 |

Review queue chưa được kiểm duyệt độc lập. Tỷ lệ 42,3968% chỉ là tỷ lệ chọn mẫu dự kiến, không chứng minh đạt ngưỡng hard negative chính thức. Validation/test không được resampling.

Extended leakage screening: alias flags giảm từ 4 xuống 1; exact/near transaction duplicate flags đều bằng 0 trong phạm vi sàng lọc tên chuẩn hóa, số tiền bằng nhau và cửa sổ 3 ngày. Cặp BARRIERE CONSTRUCTION CO LLC / BARRISTER CONSTRUCTION LLC (similarity 0,9302) giữ nguyên phân vùng, chờ xác minh danh tính; chưa kết luận cùng hoặc khác pháp nhân. Chưa hoàn thành kiểm tra paraphrase ngữ nghĩa. G1 readiness audit đã kiểm tra 19 file minh chứng.

### 7.6. Review cuối tuần 2

Đối chiếu 5.000 cặp với dữ liệu nguồn cho thấy 1.462 cặp trùng chính xác tập ledger tham chiếu và 3.538 cặp không giao với tham chiếu. Trong số này, 318 cặp cùng vendor và cùng tổng tiền được giữ riêng để tránh gán âm khi còn mơ hồ. Thay bằng 318 negative review thông thường từ draft train, không thay đổi pool hoặc validation/test. Còn 148 cặp cùng vendor nhưng khác tổng tiền vẫn cần review.

| Loại mẫu dự thảo | Trước xử lý | Sau xử lý |
|---|---:|---:|
| Historical positive | 1.462 | 1.462 |
| Hard negative review | 1.500 | 1.182 |
| Negative review thông thường | 2.038 | 2.356 |
| Tổng | 5.000 | 5.000 |
| Tỷ lệ hard negative trên mẫu âm dự kiến | 42,3968% | 33,4087% |

Queue cuối gồm 1.470 context train. 318 mẫu giữ riêng không phải nhãn negative đã xác minh. Tỷ lệ toàn pool vẫn là 4,5847%; tỷ lệ chính thức chưa đo được. Đã chuẩn bị phiếu review lần một cho 5.000 cặp và phiếu review độc lập cho 1.000 cặp (20%, seed 42), coi toàn bộ queue là có khả năng cần đánh giá chủ quan để lập kế hoạch bảo thủ. Phiếu không chứa selection key hoặc đáp án lịch sử. Audit phiếu trống: 0 review thực tế, 0 cặp review kép, agreement và Cohen’s Kappa = null, 0 nhãn xác minh. Không giả định rằng chuẩn bị phiếu đồng nghĩa đã review.

Manifest v0.5 giữ nguyên 119 file của v0.4, bổ sung 13 file minh chứng review và 2 file audit cuối. Kết quả chạy thực tế `--verify-only`: 134/134 PASS, failures = [] (43 BenchRec, 77 MoteML, 14 assessment reports). Audit cuối kiểm tra 41 file minh chứng. `UPDATE_REQUIRED` trong audit phản ánh thời điểm trước cập nhật manifest; không sửa lại báo cáo lịch sử. SHA256 xác nhận tính toàn vẹn file, không xác nhận tính đúng của nhãn hoặc nghiệm thu G1.

## 8. Đối chiếu yêu cầu dataset

| Yêu cầu | Kết quả hiện tại | Trạng thái |
|---|---|---|
| ≥ 500 independent contexts | 2.486 context khảo sát | DRAFT_COUNT_MET |
| ≥ 2.000 candidate objects | 73.515 candidate khảo sát | DRAFT_COUNT_MET |
| ≥ 5.000 verified labeled pairs | 0; 5.000 mẫu đã chuẩn bị, chưa review | NOT_MET |
| ≥ 100 official test contexts | 0; 373 draft test | NOT_MET |
| ≥ 30% verified hard negatives | Chưa đo được; dự kiến 33,4087% | NOT_MEASURABLE |
| Group split | 1.112 nhóm; 70/15/15 khả thi | DRAFT_FEASIBLE |
| Leakage audit | 15 kiểm tra ID, 0 overlap; 1 alias chưa xác minh | PARTIAL_CHECKS_PASSED |
| Hard cases | 8 fixture chưa thực thi | NOT_VERIFIED |
| Verified no-match | 0 | NOT_VERIFIED |
| Source usage rights | Cần xác nhận đầy đủ | NOT_VERIFIED |
| Manifest và SHA256 (v0.6) | 157/157 file | VERIFIED |

Đạt số lượng khảo sát không đồng nghĩa đạt yêu cầu dataset chính thức.

## 9. Giới hạn và hướng xử lý

- Xác nhận quyền sử dụng dữ liệu và phạm vi dữ liệu được phép lưu trữ.
- Xác minh currency, open balance và cutoff theo nghiệp vụ ACC-MF-04.
- Hoàn thiện nhãn positive, negative, hard negative và no-match bằng quy trình review phù hợp.
- Xử lý giới hạn sinh candidate cho nhóm nhiều hóa đơn và hóa đơn có recorded amount âm.
- Duy trì source-first partition đã khảo sát; xác minh tính độc lập và phê duyệt trước khi sử dụng làm official split.
- Hoàn thiện kiểm tra entity aliases, duplicate và paraphrase.
- Không resampling hoặc huấn luyện khi chưa có split độc lập và giao thức được phê duyệt.
- Không sử dụng fixture tổng hợp làm minh chứng official test.

## 10. Trạng thái nghiệm thu

| Gate | Trạng thái |
|---|---|
| G0 — Approval | PENDING |
| G1 — Dataset acceptance | NOT_COMPLETED |
| G2 — Model experimentation | NOT_STARTED |
| G3 — System integration | NOT_STARTED |
| G4 — Acceptance | NOT_STARTED |

Tuần 2 đã hoàn thành các bước khảo sát và chuẩn bị minh chứng kỹ thuật theo kế hoạch nội bộ. Chưa đủ điều kiện nghiệm thu G1: cần phê duyệt G0, xác minh quyền sử dụng, cutoff/open balance, kiểm duyệt nhãn độc lập (bao gồm kiểm tra đồng thuận và phân xử khi áp dụng), official test và no-match, hoàn thiện leakage audit và kiểm thử hard cases. Các điều kiện chưa đạt được ghi nhận trong báo cáo và manifest.

ACC-AI-01 chỉ đề xuất nhóm đối soát. Việc xác nhận nghiệp vụ và ghi nhận kết quả thuộc ACC-MF-04 sau khi được người có thẩm quyền phê duyệt.

## Bổ sung minh chứng benchmark và liên nguồn (v0.6–v0.7)

### Kết quả bổ sung ngày 01/01/2027

MoteML là nguồn benchmark chính; BenchRec dùng khảo sát phát triển, Baltimore dùng minh chứng khảo sát bên ngoài. Không gộp các nguồn thành một tập test chính thức. Kiểm chứng lại 73.515 candidate, 5.000 cặp benchmark đã chọn và tổng tiền tham chiếu của 2.486 context bằng dữ liệu công bố. Kết quả 1.462 cặp trùng chính xác nhóm hóa đơn và 3.538 cặp không giao nhóm tham chiếu; 1.182 mẫu âm khó đề xuất (33,4087% của 3.538). Đây là nhãn theo định nghĩa benchmark, không khẳng định mọi nhóm khác là sai nghiệp vụ.

| Phân vùng MoteML | Context | Candidate | Nhóm tham chiếu tìm được |
|---|---:|---:|---:|
| Draft train | 1.740 | 51.444 | 1.471 |
| Draft validation | 373 | 11.098 | 319 |
| Draft test | 373 | 10.973 | 323 |

Baltimore: 2.000 dòng mẫu, 723 nhóm quan sát, 717 nhóm đầy đủ và cân bằng, 704 context qua sàng lọc, 1.805 dòng phân bổ. Sinh 21.120 ứng viên, audit tìm được 474/704 nhóm (67,3295%); một–một 473/474, một–nhiều 1/230. Tỷ lệ âm khó đề xuất 15,9618%. Dữ liệu là khoản phân bổ thanh toán lịch sử, không phải danh sách bút toán mở tại cutoff; không có căn cứ xác nhận số dư mở, tiền tệ, no-match hay cold-start. Quyền sử dụng cấp dataset còn chờ xác minh.

Sàng lọc liên nguồn trên 104.213 dòng/context (101.023 BenchRec, 2.486 MoteML, 704 Baltimore) không phát hiện trùng ID hoặc trùng trị tuyệt đối số tiền trong cửa sổ ngày ±3. Không kết luận độc lập về nhà cung cấp, hóa đơn, tiền tệ hoặc trùng lặp ngữ nghĩa.

Manifest v0.6 đã chạy verify-only PASS 157/157 (43 BenchRec, 80 MoteML, 15 Baltimore, 19 assessment). Audit bổ sung kiểm tra 65 file. Báo cáo `assessment_reports/G1_full_benchmark_recomputation.json` được tạo sau v0.6; quy trình v0.7 bổ sung đúng báo cáo này (dự kiến 158 file), không sửa các minh chứng đã hash. Chỉ ghi PASS v0.7 sau khi chạy xác minh thực tế.

Hai bảng hỗ trợ phân loại 5.000 và 1.000 lượt dựa trên nhãn benchmark được giữ ngoài inventory nghiệm thu; không phải hai lượt gán nhãn độc lập. Review thực tế = 0; Cohen’s Kappa chưa đo được; nhãn nghiệp vụ xác minh = 0; test chính thức = 0. G0 PENDING, G1 NOT_COMPLETED. Chưa train, chưa baseline chính thức, chưa tích hợp.

### Lệnh tái lập minh chứng mới

```powershell
python -B "$s/validate_labels.py" audit_moteml_benchmark_full --data-root $d --output "$d/assessment_reports/G1_full_benchmark_recomputation.json"
python -B "$s/build_dataset_manifest.py" --benchmark-final --data-root $d --output $m
python -B "$s/build_dataset_manifest.py" --verify-only --data-root $d --output $m
```

Chỉ chạy `--benchmark-final` trên manifest v0.6 đã xác minh; nếu đã nâng cấp chỉ chạy verify-only.


## Bổ sung phạm vi benchmark lịch sử (01/01/2027)

Theo thông tin Như Thảo cung cấp, Leader Phước đã đồng ý hướng benchmark lịch sử MoteML. Cần lưu văn bản/tin nhắn xác nhận phạm vi ngoại lệ DATA-04; chưa kiểm tra trực tiếp minh chứng này. Phạm vi nhãn là khớp chính xác nhóm hóa đơn lịch sử (1) hoặc không giao với nhóm lịch sử (0), không phải kết luận đúng/sai nghiệp vụ. Nhãn chủ quan và đánh giá độc lập không được giả lập.

Audit phạm vi kiểm tra lại ID context, ledger, entity, candidate và 5.000 nhãn train; ngưỡng số lượng và hard negative đề xuất là tiêu chí kỹ thuật benchmark. Tập draft_test 373 context đã được khảo sát, không phải holdout chưa mở; 323 context tìm được nhóm lịch sử, 50 context thiếu nhóm không được gọi là no-match. Currency, open balance, cutoff, alias ngữ nghĩa và no-match chưa xác minh. G0 PENDING, G1 NOT_COMPLETED cho tới khi có nghiệm thu đúng thẩm quyền. Không train trong bước này.

Lệnh mới: `audit_dataset_requirements.py --benchmark-scope --data-root <data-root> --output <data-root>/assessment_reports/G1_benchmark_scope_audit.json`; sau đó `build_dataset_manifest.py --benchmark-scope --data-root <data-root> --output <manifest>` nâng v0.7 lên v0.8 nếu toàn bộ checksum hợp lệ.
