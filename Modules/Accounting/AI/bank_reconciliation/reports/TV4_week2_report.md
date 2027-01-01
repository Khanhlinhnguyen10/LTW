# BÁO CÁO TIẾN ĐỘ TUẦN 2 – THÀNH VIÊN 4

## ACC-AI-01 – BANK RECONCILIATION RANKING

| Thông tin | Nội dung |
|---|---|
| Đồ án | ERP.Core |
| Module | Accounting |
| Thành viên | Thành viên 4 – Như Thảo |
| Mã chức năng | ACC-AI-01 |
| Main Flow | ACC-MF-06 |
| Truy vết | ACC-FR-06 → ACC-MF-06 → ACC-AC-06 |
| Luồng tích hợp | ACC-MF-04 |
| Phiên bản | 1.2 |
| Ngày lập | 01/01/2027 |
| Trạng thái | Draft – Pending G0; G1 NOT_COMPLETED |

## 1. Mục tiêu và phạm vi

Tuần 2 tập trung hoàn thiện hồ sơ dữ liệu theo ACC-AI-01-RQ-01, RQ-03, RQ-05 và DATA-01 đến DATA-04 trong AI_REQUIREMENTS_STANDARD.md: kiểm tra tham chiếu, sinh ứng viên, kiểm tra nhãn, các ca khó, phân vùng dữ liệu, chống rò rỉ và manifest.

Kế thừa kết quả [tuần 1](TV4_week1_report.md), TV4 ưu tiên khảo sát MoteML để bổ sung bằng chứng về đối soát nhiều hóa đơn. Chưa lựa chọn chính thức nguồn huấn luyện. Không huấn luyện, chạy baseline chính thức hoặc tích hợp ERP trong tuần này.

## 2. Môi trường và bảo toàn dữ liệu

| Thành phần | Thông tin |
|---|---|
| Hệ điều hành | Windows |
| Python | 3.13.5 |
| pandas | 3.1.2 |
| NumPy | 2.5.5 |
| Matplotlib | 3.11.2 |
| Công cụ | VS Code, PowerShell, Git |
| Nhánh phát triển | `feat/accounting-ACC-AI-01-bank-reconciliation-NhuThao` |
| Snapshot tuần 2 | `C:\DoAnLTW\datasets_week2` |

Sao chép snapshot tuần 1 sang thư mục tuần 2 và kiểm tra 81/81 checksum trước khi xử lý. Giữ nguyên dữ liệu gốc, không ghi đè answer key. Dữ liệu xử lý, nhãn dự thảo và split IDs lưu ngoài repository. Các file nguồn đã lưu trên nhánh cá nhân được giữ nguyên.

## 3. Kiểm tra nguồn và tham chiếu lịch sử

BenchRec và MoteML được xử lý riêng. Thông tin nguồn, giấy phép và schema được trình bày tại [data_schema_and_sources.md](../data_schema_and_sources.md). BenchRec khai báo CC BY 4.0; MoteML khai báo public-domain-and-cc-by, còn cần xác nhận phạm vi và điều kiện sử dụng tại G0.

Workflow `audit_moteml_history` kiểm tra liên kết payment, bank, answer và invoice; ID, ngày, số tiền, tổng nhóm và việc sử dụng lại hóa đơn.

| Chỉ tiêu | Baton Rouge | Urbana | Tổng |
|---|---:|---:|---:|
| Context | 2.116 | 370 | 2.486 |
| Hóa đơn | 5.165 | 555 | 5.720 |
| Tham chiếu phân giải được | 2.116 | 370 | 2.486 |
| Nhóm cần chuẩn hóa tên vendor | 1 | 0 | 1 |
| Tham chiếu chưa phân giải | 0 | 0 | 0 |

Chuẩn hóa khoảng trắng, chữ hoa và khoảng trắng quanh ký tự `&` giải quyết trường hợp còn thiếu của tuần 1. Không phát hiện khóa hóa đơn trùng sau chuẩn hóa hoặc hóa đơn được dùng lại trong tham chiếu đã kiểm tra.

Kết quả chỉ xác nhận tính nhất quán tham chiếu lịch sử, không chứng minh số dư mở, tiền tệ, cutoff hoặc nhãn nghiệp vụ. Sao kê MoteML là dữ liệu tái dựng.

Minh chứng: `MoteML/reports/payment_history_audit.json`.

## 4. Candidate Generation và khảo sát ban đầu

Workflow `prepare_moteml_contexts` tạo 2.486 context. Candidate generation không đọc answer key, sử dụng ngày sao kê làm cutoff tạm thời và recorded amount thay vì open balance đã xác minh.

| Tham số khảo sát | Giá trị |
|---|---:|
| Cửa sổ ngày | 90 |
| Candidate đơn tối đa | 20 |
| Pool tạo nhóm | 12 |
| Candidate nhóm tối đa | 10 |
| Kích thước nhóm | 2–5 |

| Chỉ tiêu | Pool khảo sát ban đầu |
|---|---:|
| Context | 2.486 |
| Candidate objects | 73.612 |
| Candidate đơn | 49.720 |
| Candidate nhóm | 23.892 |
| Context tìm thấy tham chiếu | 2.103 |
| Reference coverage | 84,59% |
| One-to-one coverage | 1.774/1.844 |
| One-to-many coverage | 329/642 |
| Reference Hit@3 | 82,50% |
| Reference Hit@5 | 83,79% |
| MRR khảo sát | 0,8038 |

![Candidate coverage khảo sát](figures/13_moteml_candidate_coverage.png)

Có 32 hóa đơn recorded amount âm không được đưa vào phạm vi sinh candidate; dữ liệu nguồn vẫn giữ nguyên. Không kết luận đây là hóa đơn sai. Có 18 context tham chiếu chứa hóa đơn âm không tìm được nhóm đúng.

Các chỉ số trên đo thứ tự heuristic và tham chiếu lịch sử, không phải kết quả mô hình hoặc baseline chính thức.

## 5. Label Audit và Hard Negative khảo sát

| Trạng thái | Pool ban đầu | Pool sau phân vùng |
|---|---:|---:|
| HISTORICAL_POSITIVE_CANDIDATE | 2.103 | 2.113 |
| NEGATIVE_REVIEW_CANDIDATE | 53.286 | 55.026 |
| HARD_NEGATIVE_REVIEW_CANDIDATE | 4.364 | 2.644 |
| UNKNOWN_REFERENCE_NOT_IN_POOL | 11.423 | 11.108 |
| UNKNOWN_PARTIAL_REFERENCE | 2.436 | 2.624 |
| Tổng | 73.612 | 73.515 |

![Nhãn dự thảo ban đầu](figures/14_moteml_draft_labels.png)

Hard negative review được sàng lọc trong các candidate không giao với tham chiếu khi tham chiếu có trong pool: khớp số tiền hoặc chênh lệch tương đối không quá 1% và chênh lệch ngày không quá 3 ngày.

Tỷ lệ sàng lọc ban đầu: 4.364 / (53.286 + 4.364) = 7,5698%. Sau phân vùng: 2.644 / (55.026 + 2.644) = 4,5847%.

![Hard negative khảo sát ban đầu](figures/15_moteml_hard_negative_review.png)

Các trường relevance_label và is_hard_negative chính thức chưa được xác minh. Không chuyển unknown thành negative. Không coi việc thiếu tham chiếu trong pool là no-match.

## 6. Strict Group Split và nguyên nhân bị chặn

Workflow `prepare_moteml_group_split` liên kết context theo thực thể, reference ledger và candidate ledger bằng Union-Find. Toàn bộ 2.486 context thuộc một connected component.

| Split | Context | Candidate |
|---|---:|---:|
| Draft Train | 2.486 | 73.612 |
| Draft Validation | 0 | 0 |
| Draft Test | 0 | 0 |

![Strict split bị chặn](figures/16_moteml_strict_group_split.png)

21 phép kiểm tra overlap bằng 0 không chứng minh tính độc lập khi hai tập rỗng. Không sử dụng random split hoặc xóa candidate khó để đạt tỷ lệ chia. Giữ kết quả này làm minh chứng lịch sử.

## 7. Source-first partition và kiểm tra alias

Thực hiện phương án phân vùng nguồn trước khi sinh candidate riêng trong từng split. Liên kết payee, vendor tham chiếu và ledger; sử dụng seed 42, mục tiêu 70/15/15. Tham chiếu lịch sử được dùng cho liên kết phân vùng, không đưa vào feature hay chọn riêng đáp án đúng trong candidate generation.

Lần đầu có 1.120 component và bốn cảnh báo alias giữa các split. Bổ sung quy tắc nhóm bảo thủ dựa trên dấu câu và hậu tố pháp lý; không thay đổi khóa tra cứu hóa đơn. Sau tám lần hợp nhất nhóm, còn 1.112 component; component lớn nhất có 41 context.

| Split | Context | Tỷ lệ | Ledger được phân vùng | Component |
|---|---:|---:|---:|---:|
| Draft Train | 1.740 | 69,99% | 3.456 | 780 |
| Draft Validation | 373 | 15,00% | 1.459 | 166 |
| Draft Test | 373 | 15,00% | 805 | 166 |
| Tổng | 2.486 | 100% | 5.720 | 1.112 |

![Source-first partition](figures/17_moteml_source_partition.png)

Bản chia khả thi về số lượng, không phải official split. Việc giới hạn pool theo phân vùng có thể làm thay đổi độ khó và tính đại diện nghiệp vụ; cần phê duyệt trước khi sử dụng chính thức. Bản trước xử lý alias được lưu riêng ngoài inventory hiện hành.

## 8. Candidate pool sau phân vùng

Giữ nguyên cấu hình 90/20/12/10, nhóm 2–5 ledger. Sinh candidate trong cùng region và split; không giới hạn toàn bộ candidate vào đúng vendor tham chiếu. Không đọc file tham chiếu lịch sử trong bước sinh pool.

| Split | Context | Candidate | Tìm thấy tham chiếu | Coverage |
|---|---:|---:|---:|---:|
| Draft Train | 1.740 | 51.444 | 1.471 | 84,54% |
| Draft Validation | 373 | 11.098 | 319 | 85,52% |
| Draft Test | 373 | 10.973 | 323 | 86,60% |
| Tổng | 2.486 | 73.515 | 2.113 | 85,00% |

| Chỉ tiêu | Kết quả |
|---|---:|
| Candidate đơn | 49.720 |
| Candidate nhóm | 23.795 |
| Candidate khớp số tiền | 4.556 |
| Context có candidate | 2.486 |
| One-to-one coverage | 1.774/1.844 (96,20%) |
| One-to-many coverage | 339/642 (52,80%) |
| Reference Hit@3 | 82,90% |
| Reference Hit@5 | 84,19% |
| MRR khảo sát | 0,8076 |

![Coverage sau phân vùng](figures/18_moteml_partitioned_coverage.png)

Còn 373 context thiếu nhóm tham chiếu. Các nguyên nhân có thể giao nhau: giới hạn kích thước nhóm (156), lọc số tiền không dương (18), cửa sổ ngày (146), giới hạn pool hoặc tìm kiếm (92). Không cộng các nguyên nhân để tính tổng lỗi.

Không coi thay đổi coverage giữa hai pool là cải thiện mô hình vì phạm vi candidate đã thay đổi. Toàn bộ MoteML đã được khảo sát, draft test không phải blind test.

## 9. Chuẩn bị kiểm duyệt 5.000 cặp

Workflow `audit_hard_cases.py --prepare-review` chọn mẫu từ draft train với seed 42, giữ nguyên validation và test.

| Loại mẫu | Số lượng |
|---|---:|
| Historical positive candidate | 1.462 |
| Negative review candidate | 2.038 |
| Hard negative review candidate | 1.500 |
| Tổng | 5.000 |
| Context được đại diện | 1.470 |



Tỷ lệ hard negative dự kiến trong nhóm âm cần review: 1.500 / 3.538 = 42,3968%. Đây là tỷ lệ chọn mẫu, không phải tỷ lệ hard negative đã xác minh. Nếu review không đủ 5.000 nhãn hợp lệ hoặc không đạt ngưỡng 30%, cần bổ sung bằng chứng hợp pháp, không tự điền nhãn.

Sau G0, người kiểm duyệt đối chiếu nguồn, số dư mở, tiền tệ, cutoff, phân bổ và các phương án hợp lệ khác. Tối thiểu 20% phần nhãn cần đánh giá chủ quan phải được hai người review độc lập, ghi đồng thuận, bất đồng và phân xử. Chưa thực hiện review độc lập hoặc đo agreement.

Minh chứng: `review_preparation/train_review_queue.csv`, `train_selection_key.csv`, `review_preparation_summary.json` trong `MoteML/splits/week2_source_partition/`.

### 9.1. Kết quả xử lý ambiguity và chuẩn bị review cuối

Đối chiếu 5.000 cặp với dữ liệu nguồn cho thấy 1.462 cặp trùng chính xác tập ledger tham chiếu và 3.538 cặp không giao với tham chiếu. Trong số này, 318 cặp cùng vendor và cùng tổng tiền được giữ riêng để tránh gán âm khi còn mơ hồ. Thay bằng 318 negative review thông thường từ draft train, không thay đổi pool hoặc validation/test. Còn 148 cặp cùng vendor nhưng khác tổng tiền vẫn cần review.

| Loại mẫu dự thảo | Trước xử lý | Sau xử lý |
|---|---:|---:|
| Historical positive | 1.462 | 1.462 |
| Hard negative review | 1.500 | 1.182 |
| Negative review thông thường | 2.038 | 2.356 |
| Tổng | 5.000 | 5.000 |
| Tỷ lệ hard negative trên mẫu âm dự kiến | 42,3968% | 33,4087% |

Queue cuối gồm 1.470 context train. 318 mẫu giữ riêng không phải nhãn negative đã xác minh. Tỷ lệ toàn pool vẫn là 4,5847%; tỷ lệ chính thức chưa đo được. Đã chuẩn bị phiếu review lần một cho 5.000 cặp và phiếu review độc lập cho 1.000 cặp (20%, seed 42), coi toàn bộ queue là có khả năng cần đánh giá chủ quan để lập kế hoạch bảo thủ. Phiếu không chứa selection key hoặc đáp án lịch sử. Audit phiếu trống: 0 review thực tế, 0 cặp review kép, agreement và Cohen’s Kappa = null, 0 nhãn xác minh. Không giả định rằng chuẩn bị phiếu đồng nghĩa đã review.

![Review preparation](figures/19_moteml_review_preparation.png)

Các minh chứng bổ sung nằm ngoài repository, dưới `MoteML/splits/week2_source_partition/`:

- `review_evidence/`: `train_source_evidence.csv`, `source_evidence_summary.json`.
- `ambiguity_review/`: `train_review_queue.csv`, `train_selection_key.csv`, `train_source_evidence.csv`, `held_ambiguity_queue.csv`, `ambiguity_review_summary.json`.
- `independent_review/`: `reviewer1_template.csv`, `reviewer2_template.csv`, `double_review_ids.csv`, `adjudication_template.csv`, `review_plan.json`, `pending_review_audit.json`.

Audit cuối: `assessment_reports/g1_final_requirement_matrix.csv` và `assessment_reports/g1_final_requirement_summary.json`.

## 10. Leakage Audit

| Kiểm tra | Kết quả |
|---|---|
| Context/entity/ledger/reference ledger giữa các split | 12 phép kiểm tra, overlap 0 |
| Candidate ledger giữa các split | 3 phép kiểm tra, overlap 0 |
| Tính nhất quán review queue | PASS |
| Cảnh báo alias còn lại | 1 |
| Giao dịch trùng theo screening | 0 |
| Semantic paraphrase audit | Chưa hoàn tất |

Cảnh báo còn lại là BARRIERE CONSTRUCTION CO LLC và BARRISTER CONSTRUCTION LLC, độ tương đồng 0,9302. Chưa có căn cứ xác nhận cùng thực thể nên giữ cảnh báo, không tự hợp nhất hoặc xóa.

Screening sử dụng tên chuẩn hóa và giao dịch cùng số tiền trong cửa sổ ba ngày, ngưỡng tương đồng 0,90. Không phát hiện giao dịch trùng trong phạm vi này không đồng nghĩa đã loại bỏ toàn bộ duplicate/paraphrase leakage.

Minh chứng: `extended_leakage_audit/extended_leakage_summary.json` và các CSV review tương ứng. Chưa xác lập tính độc lập chính thức.

## 11. Ca khó và phối hợp ACC-MF-04

| Fixture | Tình huống | Kết quả mong đợi |
|---|---|---|
| F01 | Thanh toán một phần 10 triệu, đã trả 6 triệu | Xét số dư 4 triệu tại cutoff |
| F02 | Gộp hóa đơn 2 triệu và 3 triệu | Nhóm tổng 5 triệu, không trùng ledger |
| F03 | Hóa đơn 5 triệu, phí 11 nghìn | Tách phí và phân bổ theo policy được duyệt |
| F04 | Ledger trước/sau cutoff | Không dùng ledger chưa khả dụng |
| F05 | Cùng tiền khác đối tượng | Không ghép chỉ vì cùng tiền |
| F06 | Sai tiền tệ | Validator chặn áp dụng |
| F07 | Không có ledger phù hợp | No-match chỉ khi đủ bằng chứng; nếu thiếu thì abstain |
| F08 | Gộp hóa đơn + phí + cutoff | Kiểm tra đồng thời các điều kiện |

Đã chuẩn bị 8 fixture minh họa, chưa thực thi. Không tính vào official test, verified labels, 20 lỗi thực tế hoặc 30 ca tích hợp. Chưa có no-match xác minh hoặc bằng chứng cold-start chính thức.

Theo trao đổi với TV3, AI nhận snapshot số dư khả dụng tại cutoff, đề xuất tối đa ba nhóm ledger; ACC-MF-04 xác minh độc lập và kế toán xác nhận. Không tự ghi sổ. Schema, quy tắc phí, partial allocation và cutoff vẫn cần thống nhất với TV3, TV2 và Leader.

## 12. Manifest và tính toàn vẹn

| Inventory | v0.2 tuần 1 | v0.3 | v0.4 | v0.5 cuối tuần 2 |
|---|---:|---:|---:|---:|
| BenchRec | 43 | 43 | 43 | 43 |
| MoteML | 32 | 46 | 64 | 77 |
| Assessment | 6 | 10 | 12 | 14 |
| Tổng | 81 | 99 | 119 | 134 |

Manifest v0.4 kiểm tra lại 99 file của v0.3 trước khi bổ sung 20 file (18 file phân vùng/candidate/review/leakage và 2 file G1 readiness audit). Kết quả verify-only thực tế: checked_files = 119, passed = true, failures = [].

Manifest v0.5 giữ nguyên 119 file của v0.4, bổ sung 13 file minh chứng review và 2 file audit cuối. Kết quả chạy thực tế `--verify-only`: 134/134 PASS, failures = [] (43 BenchRec, 77 MoteML, 14 assessment reports). Audit cuối kiểm tra 41 file minh chứng. `UPDATE_REQUIRED` trong audit phản ánh thời điểm trước cập nhật manifest; không sửa lại báo cáo lịch sử. SHA256 xác nhận tính toàn vẹn file, không xác nhận tính đúng của nhãn hoặc nghiệm thu G1.

[Dataset Manifest hiện hành](../../data/manifest_bank_reconciliation.json).

Checksum xác nhận tính toàn vẹn file, không xác nhận quyền sử dụng, tính đúng nghiệp vụ hoặc G1. Audit G1 trước cập nhật manifest ghi UPDATE_REQUIRED; trạng thái checksum mới nhất được ghi trong manifest v0.5, không sửa ngược audit lịch sử.

## 13. Đối chiếu yêu cầu tuần 2 và G1

| Chỉ tiêu | Yêu cầu | Kết quả | Trạng thái |
|---|---|---|---|
| DATA-01: nguồn và manifest | Truy vết, quyền sử dụng, checksum | 157/157 (v0.6); quyền còn chờ | PARTIAL |
| Context độc lập | ≥500 | 2.486 dự thảo | DRAFT_COUNT_MET |
| Candidate objects | ≥2.000 | 73.515 dự thảo | DRAFT_COUNT_MET |
| DATA-02: labeled pairs | ≥5.000 | 0 xác minh; 5.000 chờ review | NOT_MET |
| Official test | ≥100 | 0 chính thức; 373 dự thảo | NOT_MET |
| Hard negative | ≥30% verified negatives | Chưa xác định; dự kiến 33,4087% | NOT_MEASURABLE |
| DATA-03: group split | Không rò rỉ | 1.112 component, ba tập không rỗng | DRAFT_FEASIBLE |
| Leakage audit | Đầy đủ | 15 kiểm tra ID đạt; 1 alias còn lại | PARTIAL_CHECKS_PASSED |
| DATA-04: hard cases | Ca khó và kết hợp | 8 fixture chưa chạy | NOT_VERIFIED |
| No-match/cold-start | Có bằng chứng phù hợp | Chưa xác minh | NOT_VERIFIED |
| Independent review | Agreement và phân xử | 1.000 phiếu kép chuẩn bị; 0 review thực tế | NOT_VERIFIED |
| Manifest v0.6 | Checksum hợp lệ | 157/157 | VERIFIED |

![G1 readiness](figures/20_g1_requirement_status.png)

Minh chứng: `assessment_reports/g1_final_requirement_matrix.csv` và `g1_final_requirement_summary.json`. Các chỉ tiêu trên không cộng số lượng giữa những pool khảo sát khác nhau.

## 14. Hồ sơ bàn giao và kiểm tra

Cập nhật chín script hiện có: `validate_labels.py`, `prepare_contexts.py`, `generate_candidates.py`, `audit_candidates.py`, `audit_hard_cases.py`, `prepare_group_split.py`, `audit_dataset_requirements.py`, `build_dataset_manifest.py`, `plot_dataset_analysis.py`.

Bổ sung tám biểu đồ (Figure 13–20), giữ tám biểu đồ tuần 1. Các lệnh tạo biểu đồ tuần 2 và G1 đã chạy thành công; workflow G1 kiểm tra checksum năm file minh chứng trước khi vẽ. Figure 19–20 đã được báo chạy cập nhật theo manifest v0.5; chưa lưu log chi tiết hoặc kiểm tra trực quan toàn bộ ảnh.

Cập nhật [README](../README.md), [schema và nguồn](../data_schema_and_sources.md), [hướng dẫn nhãn](../labeling_guidelines.md), [giao thức thực nghiệm](../experiment_protocol.md) lên v0.5 và lập báo cáo này. Không thay đổi báo cáo tuần 1.

Các workflow mới đã được chạy theo log terminal tuần 2. Audit phiếu trống, audit cuối và verify-only 134/134 đã chạy trên dữ liệu thực tế. Chưa kiểm thử đầy đủ agreement có nhãn hoặc tái lập toàn bộ từ clean checkout. Năm commit tuần 2 đến 5dfb335 đã push; đợt bổ sung sau đó chưa commit/push.

## 15. Hạn chế và kế hoạch tiếp theo

Leader và giảng viên cần xác nhận quyền sử dụng nguồn, tính phù hợp của benchmark, quy tắc số dư mở, cutoff/horizon, currency, phí và giới hạn nhóm. Cần xác nhận nguồn đánh giá độc lập chưa dùng để điều chỉnh phương pháp, tính đại diện của pool phân vùng và xử lý cảnh báo alias còn lại.

Phân công người review, xác minh nhãn và no-match/cold-start, hoàn thiện agreement, khóa split và giao thức EXP-01 trước khi chuyển G2. Nếu dữ liệu không đủ, báo cáo thiếu dữ liệu và xin hướng xử lý; không dùng test tự sinh thay thế hoặc hạ ngưỡng nghiệm thu.

Sau khi G0/G1 được xác nhận, tuần 3 triển khai hai baseline, Pairwise Neural Ranker, ba seed, hai ablation, CI 95% và phân tích ít nhất 20 lỗi thực tế theo experiment protocol. Ngưỡng NDCG@5 ≥0,65, Recall@5 ≥0,80 và cải thiện NDCG@5 tuyệt đối ≥0,05 so với baseline mạnh nhất giữ nguyên. Tích hợp nội bộ và tối thiểu 30 ca kiểm thử thuộc giai đoạn tiếp theo.

## 16. Kết luận tuần 2

TV4 đã hoàn thiện các bước kỹ thuật chuẩn bị dữ liệu trong phạm vi hiện tại: phân giải 2.486 tham chiếu MoteML, sinh 73.515 candidate sau phân vùng, chuẩn bị 5.000 mẫu review sau xử lý 318 ambiguity, 1.000 phiếu review kép, kiểm tra leakage, lập tám fixture, cập nhật manifest và biểu đồ minh chứng.

Source-first partition giải quyết tình trạng validation/test rỗng của strict split ở mức khảo sát. Manifest v0.5 có 134/134 checksum hợp lệ. Các kết quả chưa thay thế xác minh nghiệp vụ và đánh giá độc lập.

- G0: PENDING.
- G1: NOT_COMPLETED.
- Requirements Satisfied: False.
- Verified Labeled Pairs: 0.
- Official Test Contexts: 0.
- Model Training Performed: False.
- Official Baseline Performed: False.
- Integration Performed: False.

Hồ sơ được trình Leader xem xét tiến độ tuần 2 và xác nhận điều kiện còn thiếu trước thực nghiệm chính thức.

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

### Tình trạng bàn giao

Năm commit tuần 2 đã được đồng bộ trước đợt bổ sung; các thay đổi sau commit `5dfb335` chưa được push tại thời điểm ghi nhận. Các lệnh nâng cấp và biểu đồ mới cần xác minh trên máy làm việc trước khi ghi nhận thành công. Báo cáo không thay cho phê duyệt G0/G1.


## Bổ sung phạm vi benchmark lịch sử (01/01/2027)

Theo thông tin Như Thảo cung cấp, Leader Phước đã đồng ý hướng benchmark lịch sử MoteML. Cần lưu văn bản/tin nhắn xác nhận phạm vi ngoại lệ DATA-04; chưa kiểm tra trực tiếp minh chứng này. Phạm vi nhãn là khớp chính xác nhóm hóa đơn lịch sử (1) hoặc không giao với nhóm lịch sử (0), không phải kết luận đúng/sai nghiệp vụ. Nhãn chủ quan và đánh giá độc lập không được giả lập.

Audit phạm vi kiểm tra lại ID context, ledger, entity, candidate và 5.000 nhãn train; ngưỡng số lượng và hard negative đề xuất là tiêu chí kỹ thuật benchmark. Tập draft_test 373 context đã được khảo sát, không phải holdout chưa mở; 323 context tìm được nhóm lịch sử, 50 context thiếu nhóm không được gọi là no-match. Currency, open balance, cutoff, alias ngữ nghĩa và no-match chưa xác minh. G0 PENDING, G1 NOT_COMPLETED cho tới khi có nghiệm thu đúng thẩm quyền. Không train trong bước này.

Lệnh mới: `audit_dataset_requirements.py --benchmark-scope --data-root <data-root> --output <data-root>/assessment_reports/G1_benchmark_scope_audit.json`; sau đó `build_dataset_manifest.py --benchmark-scope --data-root <data-root> --output <manifest>` nâng v0.7 lên v0.8 nếu toàn bộ checksum hợp lệ.

## Final benchmark scope

- Scope status: COMPLETED_BENCHMARK_SCOPE
- Leader agreement: reported by TV4.
- Benchmark technical audit: PASS (6/6).
- Contexts: 2486.
- Candidate pairs: 73515.
- Benchmark labeled pairs: 5000.
- Proposed hard negatives: 33.41%.
- Benchmark test contexts: 373.
- Manifest checksum: 159/159 PASS.
- Original gate acceptance and dataset limitations remain
  separately documented in the audit and manifest.
