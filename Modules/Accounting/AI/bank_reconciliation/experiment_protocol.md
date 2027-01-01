# KẾ HOẠCH THỰC NGHIỆM (EXPERIMENT PROTOCOL) – ACC-AI-01

**Mã chức năng:** ACC-AI-01\
**Tên bài toán:** Xếp hạng phương án đối soát ngân hàng (Bank Reconciliation Ranking)\
**Truy vết:** ACC-FR-06 → ACC-MF-06 → ACC-AC-06\
**Luồng tích hợp:** ACC-MF-04\
**Người phụ trách:** Thành viên 4\
**Phiên bản:** 0.7\
**Ngày lập:** 24/12/2026\
**Ngày cập nhật:** 01/01/2027\
**Trạng thái:** Pending G0

## 1. Câu hỏi nghiệp vụ và phạm vi áp dụng

Bài toán đặt ra là tại thời điểm đối soát, dựa trên thông tin của một dòng sao kê ngân hàng và danh sách bút toán còn mở, mô hình có thể tìm kiếm và xếp hạng các nhóm bút toán phù hợp hay không.

Mô hình cần hỗ trợ đối soát một–một và một–nhiều có giới hạn, đưa ra tối đa ba nhóm ứng viên kèm điểm xếp hạng và lý do đề xuất. Nếu dữ liệu không đầy đủ hoặc không có phương án phù hợp, hệ thống trả về trạng thái `abstained`.

Phương pháp thực hiện được xây dựng theo ACC-AI-01-RQ-01 đến RQ-10 trong `Modules/Accounting/REQUIREMENTS.md` và các quy định trong `AI_REQUIREMENTS_STANDARD.md`.

Tham khảo nghiệp vụ: Microsoft Dynamics 365 Business Central – Reconcile bank accounts with Copilot.

https://learn.microsoft.com/en-us/dynamics365/business-central/bank-reconciliation-with-copilot

Kết quả AI chỉ được sử dụng để hỗ trợ kế toán trong ACC-MF-04, không tự ghi sổ, tự thanh toán hoặc thay đổi chứng từ gốc. Việc áp dụng kết quả phải qua validator số dư, tiền tệ, quyền, phiên bản dữ liệu và xác nhận của kế toán.

## 2. Đơn vị dự đoán, target và cutoff

Đơn vị dự đoán là một context gồm dòng sao kê ngân hàng, snapshot các bút toán còn mở và thông tin phân bổ trước thời điểm đối soát.

Mỗi context có một tập nhóm ứng viên. Mô hình thực hiện xếp hạng các nhóm này dựa trên mức độ phù hợp với dòng sao kê.

Ground truth là nhóm bút toán đúng được xác minh từ dữ liệu nguồn và review theo hướng dẫn gán nhãn.

Các nhãn sử dụng gồm:

- Positive: nhóm ứng viên đúng đã xác minh.
- Negative và hard negative: nhóm sai đã xác minh, trong đó hard negative có đặc điểm gần giống nhóm đúng.
- Unknown: chưa đủ căn cứ xác định nhãn.
- No-match: đã xác nhận không có nhóm đối soát đúng trong phạm vi xét.

Cutoff là thời điểm hệ thống chốt snapshot để tạo đề nghị đối soát. Mọi đặc trưng đầu vào chỉ được tính từ dữ liệu đã tồn tại tại thời điểm này.

Không sử dụng bút toán tạo sau cutoff, thông tin phân bổ phát sinh sau cutoff hoặc các trường chứa đáp án làm đầu vào mô hình.

Trong bước khảo sát MoteML, ngày sao kê được sử dụng làm cutoff tạm thời. Quy tắc cutoff chính thức, horizon xác nhận nhãn và cửa sổ quan sát sẽ được thống nhất sau khi xác minh đầy đủ ngữ nghĩa thời gian của hai nguồn.

## 3. Đặc trưng đầu vào và sinh ứng viên

### 3.1. Đặc trưng đầu vào

Mô hình dự kiến sử dụng bốn nhóm đặc trưng chính:

| Nhóm đặc trưng | Nội dung |
|---|---|
| Số tiền | Số tiền giao dịch, tổng tiền ứng viên, chênh lệch tuyệt đối và tương đối, số dư còn mở |
| Thời gian | Ngày giao dịch, ngày bút toán, khoảng cách ngày, tuổi bút toán tại cutoff |
| Văn bản | Diễn giải sao kê, diễn giải bút toán, thông tin đối tác, độ tương đồng văn bản |
| Nghiệp vụ | Tiền tệ, chiều thu/chi, số lượng bút toán, số tiền đã phân bổ, trạng thái còn mở |

Các phép tính liên quan đến tiền sử dụng Decimal hoặc đơn vị tiền nhỏ nhất phù hợp để tránh sai số khi kiểm tra nghiệp vụ.

Những trường chứa thông tin đáp án như `matchId`, `targetAllocation` và `invoice_ids` không được sử dụng làm feature. Thông tin vendor trong answer_key cũng không được sử dụng để thu hẹp candidate pool theo đáp án.

### 3.2. Sinh nhóm ứng viên

Candidate generation được thực hiện trước khi xếp hạng. Các ứng viên được tạo từ những bút toán có đủ điều kiện tại cutoff.

Phương án dự kiến:

- Tạo nhóm một–một từ từng bút toán phù hợp.
- Tạo nhóm một–nhiều từ các bút toán có khả năng kết hợp.
- Thu hẹp không gian tìm kiếm dựa trên số tiền, ngày, diễn giải và điều kiện nghiệp vụ.

Số lượng ứng viên tối đa, giới hạn số bút toán trong nhóm và cửa sổ ngày sẽ được xác định trên dữ liệu phát triển, sau đó khóa trước khi đánh giá test cuối.

MoteML có nhóm thanh toán gồm tới 106 hóa đơn. Những nhóm vượt giới hạn tìm kiếm phải được thống kê riêng, không tự loại bỏ để làm tăng kết quả đánh giá.

Không sử dụng ground truth để đưa riêng nhóm đúng vào candidate pool khi đánh giá. Cần báo cáo tỷ lệ tìm được nhóm đúng ở bước candidate generation.

## 4. Quy mô dữ liệu và chiến lược chia tập

### 4.1. Nguồn dữ liệu

BenchRec là nguồn khảo sát ban đầu. Các file Train và Eval có tổng cộng 219.025 dòng giao dịch; tập Train có 56.074 nhóm matchId. Việc lựa chọn nguồn huấn luyện chính thức chưa được phê duyệt.

MoteML có 2.486 khoản thanh toán và 5.720 bản ghi hóa đơn. Tuần 1 ánh xạ được 2.485 nhóm; tuần 2 ánh xạ được 2.486 nhóm sau chuẩn hóa vendor. Đây là tham chiếu lịch sử, chưa phải nhãn chính thức.

Chi tiết nguồn, giấy phép và kết quả khảo sát được trình bày trong `data_schema_and_sources.md`. Các số liệu trên chưa phải số mẫu huấn luyện hợp lệ cuối cùng.

### 4.2. Quy mô tối thiểu

| Tiêu chí | Yêu cầu |
|---|---:|
| Contexts độc lập | ≥ 500 |
| Candidate objects | ≥ 2000 |
| Cặp có nhãn | ≥ 5000 |
| Test contexts | ≥ 100 |
| Hard negatives trên tổng negatives | ≥ 30% |

Ngoài quy mô trên, dataset phải có các trường hợp no-match, cold-start và candidate pool phù hợp với nghiệp vụ.

### 4.3. Chiến lược chia tập

Tỷ lệ chia tập dự kiến là 70% train, 15% validation và 15% test.

Nhóm sử dụng group split theo context, nguồn dữ liệu và thực thể liên quan để tránh cùng một giao dịch hoặc nhóm đối soát xuất hiện trong nhiều tập.

Tỷ lệ chia chỉ được áp dụng nếu tập test có ít nhất 100 contexts độc lập. Nếu số mẫu sau làm sạch không đủ, cần điều chỉnh tỷ lệ và được phê duyệt trước khi huấn luyện.

Các nguyên tắc chống data leakage:

- Chia tập trước augmentation, oversampling và các bước học chuẩn hóa dữ liệu.
- Chỉ fit scaler, vocabulary và các thành phần học từ dữ liệu trên train.
- Không sử dụng tập test để lựa chọn checkpoint, siêu tham số hoặc ngưỡng abstain.

BenchRec Eval/Solution đã được sử dụng để khảo sát cấu trúc và tính toàn vẹn nhãn, vì vậy không xem đây là tập dữ liệu hoàn toàn chưa từng được kiểm tra. Tập test cuối độc lập cần được xác định và ghi rõ trong manifest.

Bằng chứng G1 gồm dataset đã chuẩn hóa, hướng dẫn gán nhãn, manifest/checksum, split IDs, split hashes, phân bố nhãn, leakage audit và agreement đối với phần nhãn cần review độc lập.

### 4.4. Kết quả khảo sát tuần 1

#### Kết quả khảo sát Candidate Generation

Mẫu khảo sát BenchRec gồm 1.000 context, được lựa chọn
có điều kiện dựa trên tham chiếu lịch sử.

| Thông số | V1 | V2 |
|---|---:|---:|
| Context | 1.000 | 1.000 |
| Candidate Objects | 29.990 | 30.000 |
| Reference Coverage | 94,8% | 94,9% |
| One-to-one Coverage | 100% | 100% |
| One-to-many Coverage | 0/52 | 1/52 |
| Reference Hit@3 khảo sát | 93,9% | 94,0% |
| Reference Hit@5 khảo sát | 94,2% | 94,3% |
| MRR khảo sát | 0,930179 | 0,930513 |

Các chỉ số trên được tính bằng thứ tự ứng viên heuristic
và tham chiếu lịch sử trên cùng mẫu phát triển.

Không sử dụng các chỉ số này để tuyên bố đạt ngưỡng
nghiệm thu mô hình hoặc baseline chính thức.

V2 được giữ làm cấu hình khảo sát hiện tại.

#### Hạn chế của candidate pool

Candidate Generation hiện tại sử dụng:

- Khoảng thời gian tìm kiếm 30 ngày.
- Tối đa 20 candidate đơn.
- Tối đa 10 candidate nhóm.
- Pool tạo nhóm gồm tối đa 20 ledger.
- Nhóm gồm hai hoặc ba ledger.
- Kiểm tra tiền tệ và thời điểm giao dịch.
- Kiểm tra thời điểm import theo cutoff dự thảo.

V2 cho phép nhóm có thành viên khác dấu và thành viên
có số tiền lớn hơn số tiền giao dịch ngân hàng.

Vẫn còn 51/52 tham chiếu one-to-many không xuất hiện
trong candidate pool V2.

MoteML có 261 nhóm tham chiếu chứa hơn ba hóa đơn.

Giới hạn kích thước nhóm hiện tại chưa bao phủ đầy đủ
các cấu trúc đối soát nhiều hóa đơn quan sát được.

Số dư mở và lịch sử phân bổ chưa được xác minh.

Không sử dụng candidate pool V2 như bộ dữ liệu
đã hoàn tất nghiệm thu nghiệp vụ.

#### Phân chia dữ liệu dự thảo

##### 1. BenchRec

Đơn vị phân chia là nhóm context liên kết qua:

- Historical Match Group ID.
- Reference Ledger ID.
- Candidate Ledger ID.

Sử dụng Union-Find để xác định 547 nhóm liên kết.

Random seed: 42.

| Split | Context | Candidate | Component |
|---|---:|---:|---:|
| Draft Train | 700 | 21.000 | 384 |
| Draft Validation | 150 | 4.500 | 81 |
| Draft Test | 150 | 4.500 | 82 |

Tổng cộng 21 phép kiểm tra trùng ID đều đạt.

##### 2. MoteML

Phân chia sơ bộ theo tên đối tượng đã chuẩn hóa.

| Split | Context |
|---|---:|
| Draft Train | 1.739 |
| Draft Validation | 373 |
| Draft Test | 373 |

Tổng cộng 9 phép kiểm tra trùng ID đều đạt.

Một context có tham chiếu không đầy đủ được loại khỏi
bản chia dự thảo.

##### 3. Quy tắc sử dụng split

Toàn bộ 1.000 context BenchRec đã được sử dụng trong
quá trình khảo sát và điều chỉnh Candidate Generation.

Không được sử dụng bất kỳ phần nào của mẫu này
làm tập kiểm thử độc lập cuối cùng.

Bản chia MoteML cũng chỉ là bản dự thảo.

Chưa xác minh đầy đủ entity alias, văn bản gần trùng
và các nguy cơ leakage ngoài phạm vi kiểm tra ID.

Chưa có official test split.

### 4.5. Kết quả khảo sát tuần 2 — MoteML (snapshot v0.3)

Audit lịch sử đã ánh xạ 2.486/2.486 tham chiếu và kiểm tra tổng tiền.
Một trường hợp tại Baton Rouge được giải quyết bằng chuẩn hóa khoảng trắng
trong tên vendor. Không sửa dữ liệu nguồn hoặc answer key.

Candidate generation không đọc answer key. Cấu hình khảo sát hiện tại:

| Tham số | Giá trị |
|---|---:|
| Date window | 90 ngày |
| Maximum single candidates | 20 |
| Group search pool | 12 |
| Maximum group candidates | 10 |
| Group sizes | 2–5 |

| Chỉ tiêu | Kết quả |
|---|---:|
| Context | 2.486 |
| Candidate objects | 73.612 |
| One-to-one candidates | 49.720 |
| One-to-many candidates | 23.892 |
| Context tìm thấy tham chiếu | 2.103 |
| Reference coverage | 84,59% |
| One-to-one coverage | 1.774/1.844 (96,20%) |
| One-to-many coverage | 329/642 (51,25%) |
| Reference Hit@3 | 82,50% |
| Reference Hit@5 | 83,79% |
| Exploratory reference MRR | 0,8038 |

![Candidate reference coverage](reports/figures/13_moteml_candidate_coverage.png)

Các chỉ số được tính từ thứ tự heuristic và tham chiếu lịch sử trên dữ liệu
khảo sát. Không coi đây là baseline chính thức, kết quả mô hình hoặc test độc lập.
Không so sánh trực tiếp với BenchRec V2 như hai mô hình trên cùng tập test.

Có 383 context thiếu nhóm tham chiếu trong pool. Các nguyên nhân khảo sát:

| Nguyên nhân | Context |
|---|---:|
| GROUP_SIZE_LIMIT | 156 |
| NONPOSITIVE_AMOUNT_FILTER | 18 |
| DATE_WINDOW_FILTER | 146 |
| POOL_LIMIT_OR_SEARCH_RESTRICTION | 102 |

Một context có thể có nhiều nguyên nhân, không cộng các dòng để tính tổng lỗi.
Có 32 dòng hóa đơn âm bị loại khỏi phạm vi sinh candidate, không bị xóa khỏi
nguồn. Recorded amount chưa phải open balance; currency và cutoff chưa xác minh.
Không điều chỉnh cấu hình dựa trên đáp án để cải thiện kết quả test.

### 4.6. Strict group split tuần 2 — minh chứng lịch sử

Workflow `prepare_moteml_group_split` sử dụng Union-Find liên kết context
qua tên đối tượng chuẩn hóa, reference ledger và candidate ledger.
Seed khảo sát: 42; tỷ lệ mục tiêu 70/15/15.

| Split | Mục tiêu | Context thực tế | Candidate thực tế |
|---|---:|---:|---:|
| Draft Train | 70% | 2.486 | 73.612 |
| Draft Validation | 15% | 0 | 0 |
| Draft Test | 15% | 0 | 0 |

Toàn bộ context thuộc một connected component (100%). 21 phép kiểm tra
ID overlap cho kết quả 0, nhưng validation và test đều rỗng nên không chứng minh
được tính độc lập. Kiểm tra entity alias và duplicate/paraphrase chưa hoàn tất.
Bản chia sơ bộ tuần 1 không thay thế được strict split này.

![Strict group split feasibility](reports/figures/16_moteml_strict_group_split.png)

Hướng xử lý được đề xuất tại thời điểm snapshot v0.3 (phê duyệt sử dụng chính thức vẫn cần G0):

1. Xác định phân vùng nguồn và nhóm thực thể/ledger độc lập trước khi sinh pool.
2. Sinh candidate riêng trong từng phân vùng theo cùng quy tắc đã chốt;
   kiểm tra tính thực tế của pool, không loại ứng viên khó chỉ để giảm overlap.
3. Kiểm tra lại reference/candidate ledger, entity aliases, giao dịch trùng và
   văn bản gần trùng; ghi nhận số mẫu bị loại và lý do.
4. Nếu không đủ 100 context test độc lập hoặc pool không còn đại diện nghiệp vụ,
   báo cáo thiếu dữ liệu và xin hướng xử lý tại G0; không dùng random split.

Cần dữ liệu đánh giá độc lập chưa dùng để điều chỉnh phương pháp. Toàn bộ
MoteML hiện tại đã được khảo sát tham chiếu; không tuyên bố đây là blind test.
Tại snapshot v0.3 chưa thực hiện phương án phân vùng mới. Kết quả khảo sát tiếp theo được trình bày tại mục 4.7; chưa có official split.

### 4.7. Source-first partition — khảo sát G1 readiness (v0.4)

Để xử lý connected component duy nhất ở mục 4.6, thực hiện phân vùng nguồn trước khi sinh candidate riêng trong từng tập. Giữ nguyên snapshot strict split và cấu hình candidate tại mục 4.5 để truy vết. Đây là phương án khảo sát kỹ thuật, chưa được phê duyệt làm giao thức chính thức.

- Liên kết đối tượng thanh toán, vendor tham chiếu và ledger bằng Union-Find; dùng liên kết lịch sử để giữ nhóm cùng tập, không dùng làm feature.
- Gom bảo thủ các tên có khác biệt dấu câu hoặc hậu tố pháp nhân; không thay đổi khóa tra cứu hóa đơn theo region, vendor và invoice_id.
- Seed 42; mục tiêu 70/15/15, dung sai khảo sát ±2 điểm phần trăm. Có 8 lần gộp nhóm alias, còn 1.112 component; nhóm lớn nhất 41 context.
- Sinh candidate chỉ từ ledger cùng region và split, không đọc answer key trong bước sinh candidate. Giữ cửa sổ 90 ngày, tối đa 20 single, pool nhóm 12, tối đa 10 group, kích thước nhóm 2–5.

| Split dự thảo | Context | Tỷ lệ context | Ledger nguồn | Component | Candidate |
|---|---:|---:|---:|---:|---:|
| Train | 1.740 | 69,99% | 3.456 | 780 | 51.444 |
| Validation | 373 | 15,00% | 1.459 | 166 | 11.098 |
| Test | 373 | 15,00% | 805 | 166 | 10.973 |
| Tổng | 2.486 | 100% | 5.720 | 1.112 | 73.515 |

![Source-first partition](reports/figures/17_moteml_source_partition.png)

Cả ba tập đều có context và candidate. 12 phép kiểm tra overlap ở phân vùng nguồn và 3 phép kiểm tra candidate ledger giữa các tập không phát hiện ID giao nhau. Kết quả DRAFT_FEASIBLE chỉ chứng minh tính khả thi trong phạm vi kiểm tra, không chứng minh độc lập hoàn toàn.

### 4.8. Candidate coverage sau phân vùng

| Chỉ tiêu | Snapshot v0.3 | Source-first v0.4 |
|---|---:|---:|
| Context | 2.486 | 2.486 |
| Candidate objects | 73.612 | 73.515 |
| Single candidates | 49.720 | 49.720 |
| Group candidates | 23.892 | 23.795 |
| Candidate khớp tiền | 5.755 | 4.556 |
| Context tìm thấy tham chiếu | 2.103 | 2.113 |
| Context thiếu tham chiếu | 383 | 373 |
| Reference coverage | 84,59% | 85,00% |
| One-to-one coverage | 1.774/1.844 | 1.774/1.844 |
| One-to-many coverage | 329/642 | 339/642 |
| Reference Hit@3 | 82,50% | 82,90% |
| Reference Hit@5 | 83,79% | 84,19% |
| Exploratory reference MRR | 0,8038 | 0,8076 |

![Partitioned reference coverage](reports/figures/18_moteml_partitioned_coverage.png)

| Split dự thảo | Context có tham chiếu trong pool | Reference coverage |
|---|---:|---:|
| Train | 1.471/1.740 | 84,54% |
| Validation | 319/373 | 85,52% |
| Test | 323/373 | 86,60% |

Các pool khác nhau nên bảng đối chiếu chỉ phục vụ khảo sát dữ liệu, không phải so sánh mô hình hoặc cải thiện so với baseline mạnh nhất. Phân vùng nguồn làm thay đổi không gian ứng viên; cần xác nhận tính đại diện nghiệp vụ trước khi khóa giao thức. Không đưa riêng đáp án vào pool. Recorded amount chưa phải open balance; 32 dòng âm vẫn không được sinh candidate, 18 context có tham chiếu chứa dòng âm vẫn thiếu nhóm đúng. Các nguyên nhân thiếu tham chiếu gồm giới hạn nhóm 156, lọc số tiền không dương 18, cửa sổ ngày 146 và giới hạn tìm kiếm 92 (có thể giao nhau).

### 4.9. Leakage screening và điều kiện khóa split

Sau khi gộp alias bảo thủ, screening tên đối tượng còn một cặp nghi ngờ khác tập (BARRIERE CONSTRUCTION CO LLC và BARRISTER CONSTRUCTION LLC, similarity 0,9302). Chưa đủ căn cứ kết luận cùng thực thể; giữ cờ review và không tự gộp tiếp. Không phát hiện giao dịch trùng theo chữ ký chính xác hoặc gần trùng trong phạm vi screening: cùng số tiền, cửa sổ ngày 3 ngày, ngưỡng tương đồng 0,90. Đây không phải kiểm tra paraphrase ngữ nghĩa đầy đủ.

Toàn bộ 2.486 context đã được khảo sát tham chiếu trước đó. 373 draft test không phải blind test và không được tính vào official test. Cần nguồn/tập đánh giá độc lập chưa dùng để điều chỉnh phương pháp, nhãn xác nhận, kiểm tra alias và duplicate/paraphrase đầy đủ, cutoff/horizon và quyền sử dụng đã phê duyệt. Nếu không đủ điều kiện, báo cáo thiếu dữ liệu tại G0 thay vì random split hoặc dùng lại draft test làm official test.

Minh chứng tại `MoteML/splits/week2_source_partition/`: `split_metadata.json`, `leakage_report.csv`, `candidates/candidate_leakage_report.csv`, `candidates/candidate_coverage_summary.json`, `extended_leakage_audit/extended_leakage_summary.json` và `extended_leakage_audit/entity_alias_review.csv`. Split IDs và SHA256 được lưu trong snapshot và manifest; không đưa ID chi tiết vào GitHub.

## 5. Hai mô hình đối chứng (Baselines – EXP-02)

### 5.1. Baseline 1 – Exact amount/date + fuzzy text

Mã: `B1_ExactAmountDateFuzzy`.

Baseline này sử dụng các quy tắc đối soát dựa trên số tiền, khoảng cách ngày và độ tương đồng diễn giải.

Những ứng viên có số tiền phù hợp được ưu tiên, sau đó xét thêm ngày giao dịch và thông tin văn bản để phân biệt các trường hợp gần giống nhau.

Điều kiện số dư và tiền tệ được kiểm tra độc lập. Các trọng số và ngưỡng của baseline sẽ được xác định trên dữ liệu phát triển và khóa trước test.

### 5.2. Baseline 2 – Linear Ranker

Mã: `B2_LinearRanker`.

Sử dụng mô hình tuyến tính để học trọng số của các đặc trưng số tiền, ngày, văn bản và nghiệp vụ.

Hàm tính điểm:

`score(q, c) = wᵀx(q, c) + b`

Trong đó q là context, c là nhóm ứng viên, x là vector đặc trưng và w, b là các tham số được học từ tập train.

Có thể huấn luyện bằng pairwise logistic loss trên hiệu đặc trưng giữa ứng viên đúng và ứng viên sai.

Hai baseline và mô hình đề xuất sử dụng cùng split, candidate pool, thông tin tại cutoff, ground truth và cách tính metric. Ngân sách tuning cần được công bố để đảm bảo so sánh công bằng.

Baseline mạnh nhất được lựa chọn theo NDCG@5 trên validation và khóa trước khi đánh giá test.

## 6. Mô hình đề xuất

### 6.1. Kiến trúc mô hình

Mô hình dự kiến sử dụng Pairwise Neural Ranker, mã `M1_PairwiseNeuralRanker`.

Các đặc trưng số tiền, ngày và nghiệp vụ được kết hợp với vector biểu diễn văn bản từ encoder diễn giải. Sau đó, mạng MLP thực hiện tính điểm cho từng nhóm ứng viên.

Thành phần chính của mô hình gồm:

- Numeric branch xử lý đặc trưng số và nghiệp vụ.
- Text encoder xử lý diễn giải giao dịch.
- Feature fusion và MLP scoring head để tính điểm ranking.

Encoder và mô hình được vận hành nội bộ. Kiến trúc encoder cụ thể sẽ được lựa chọn dựa trên dữ liệu và khả năng phần cứng tại G0.

Mô hình phải có tham số được học từ dữ liệu, checkpoint thay đổi sau huấn luyện, train code, cấu hình và artifact checksum.

### 6.2. Hàm mất mát

Sử dụng Pairwise Logistic Ranking Loss:

`L = log(1 + exp(-(s_pos - s_neg)))`

Trong đó `s_pos` là điểm của nhóm ứng viên đúng và `s_neg` là điểm của nhóm ứng viên sai trong cùng context.

Mục tiêu của quá trình huấn luyện là giúp nhóm ứng viên đúng có điểm cao hơn nhóm sai. Các mẫu unknown không được sử dụng làm negative khi chưa xác minh.

### 6.3. Cấu hình thực nghiệm dự kiến

| Tham số | Giá trị dự kiến |
|---|---|
| Random seeds | 42, 102, 2026 |
| Learning rate | 0.0001, 0.0003, 0.001 |
| Hidden dimension | 64, 128 |
| Dropout | 0.1, 0.2 |
| Batch size | 32, 64 |
| Epoch tối đa | 30 |
| Early stopping | NDCG@5 trên validation |

Các tham số trên là cấu hình đề xuất ban đầu. Ngân sách tuning và cấu hình chính thức sẽ được chốt sau khi kiểm tra phần cứng.

Kết quả cần được báo cáo trên cả ba seed để đánh giá độ ổn định của mô hình.

### 6.4. Hard negatives và abstain

Hard negatives được lựa chọn từ những nhóm sai đã xác minh nhưng có số tiền, ngày giao dịch hoặc diễn giải gần giống nhóm đúng.

Các trường hợp sai tiền tệ hoặc vượt số dư phải được validator chặn. Cần phân biệt ứng viên sai dùng cho stress test với candidate pool hợp lệ dùng để đánh giá ranking.

Mô hình trả về `abstained` khi thiếu dữ liệu bắt buộc, không có ứng viên đủ điều kiện, không đủ căn cứ phân biệt ứng viên hoặc không đạt ngưỡng đã khóa.

Ranking score không mặc định là xác suất đúng. Ngưỡng abstain và phương pháp hiệu chuẩn confidence sẽ được xác định trên validation trước khi mở test.

### 6.5. Điều kiện sử dụng hard negatives — snapshot v0.3

MoteML có 53.286 negative review thông thường và 4.364 hard negative review,
tương ứng 7,5698% trên 57.650 candidate cần review âm. Verified labels bằng 0;
tỷ lệ hard negative chính thức chưa xác định. Không dùng nhãn dự thảo làm
positive/negative để train. Chỉ sampling trên train sau khi split và nhãn được
xác minh; giữ nguyên pool đánh giá cho baseline, mô hình và ablation.

### 6.6. Review queue trên source-first draft train (v0.4)

| Trạng thái dự thảo | Toàn pool | Train | Validation | Test |
|---|---:|---:|---:|---:|
| Historical positive | 2.113 | 1.471 | 319 | 323 |
| Negative review | 55.026 | 38.013 | 8.539 | 8.474 |
| Hard negative review | 2.644 | 2.114 | 196 | 334 |
| Unknown reference not in pool | 11.108 | 8.001 | 1.620 | 1.487 |
| Unknown partial reference | 2.624 | 1.845 | 424 | 355 |
| Tổng | 73.515 | 51.444 | 11.098 | 10.973 |

Tỷ lệ hard negative cần review toàn pool là 2.644 / (55.026 + 2.644) = 4,5847%. Đã chuẩn bị queue 5.000 cặp thuộc 1.470 draft train context, seed 42, gồm 1.462 historical positive, 2.038 negative review và 1.500 hard negative review. Tỷ lệ dự kiến trong nhóm âm được chọn là 1.500 / 3.538 = 42,3968%. Đây là lựa chọn mẫu để kiểm duyệt, không phải tập train đã gán nhãn hay tỷ lệ hard negative chính thức. Không resampling validation/test.

Xem mục 6.7 để đối chiếu queue cuối sau xử lý ambiguity.

Review queue, selection key và summary nằm trong `MoteML/splits/week2_source_partition/review_preparation/`. Giữ selection key riêng khi tổ chức review độc lập để tránh dẫn dắt người review. Chỉ dùng nhãn đã xác minh theo `labeling_guidelines.md`; tối thiểu 20% phần nhãn chủ quan được hai người review độc lập, ghi agreement và phân xử. Chưa thực hiện review hoặc xác nhận agreement. Nếu mẫu không đủ bằng chứng, giữ unknown và báo cáo thiếu; không ép nhãn để đủ 5.000. Sau khi có split và nhãn chính thức, mới khóa chiến lược sampling train và giữ nguyên pool đánh giá cho B1, B2, M1 và hai ablation.

### 6.7. Review queue cuối tuần 2 (v0.5)

Đối chiếu 5.000 cặp với dữ liệu nguồn cho thấy 1.462 cặp trùng chính xác tập ledger tham chiếu và 3.538 cặp không giao với tham chiếu. Trong số này, 318 cặp cùng vendor và cùng tổng tiền được giữ riêng để tránh gán âm khi còn mơ hồ. Thay bằng 318 negative review thông thường từ draft train, không thay đổi pool hoặc validation/test. Còn 148 cặp cùng vendor nhưng khác tổng tiền vẫn cần review.

| Loại mẫu dự thảo | Trước xử lý | Sau xử lý |
|---|---:|---:|
| Historical positive | 1.462 | 1.462 |
| Hard negative review | 1.500 | 1.182 |
| Negative review thông thường | 2.038 | 2.356 |
| Tổng | 5.000 | 5.000 |
| Tỷ lệ hard negative trên mẫu âm dự kiến | 42,3968% | 33,4087% |

Queue cuối gồm 1.470 context train. 318 mẫu giữ riêng không phải nhãn negative đã xác minh. Tỷ lệ toàn pool vẫn là 4,5847%; tỷ lệ chính thức chưa đo được. Đã chuẩn bị phiếu review lần một cho 5.000 cặp và phiếu review độc lập cho 1.000 cặp (20%, seed 42), coi toàn bộ queue là có khả năng cần đánh giá chủ quan để lập kế hoạch bảo thủ. Phiếu không chứa selection key hoặc đáp án lịch sử. Audit phiếu trống: 0 review thực tế, 0 cặp review kép, agreement và Cohen’s Kappa = null, 0 nhãn xác minh. Không giả định rằng chuẩn bị phiếu đồng nghĩa đã review.

Chưa dùng queue để huấn luyện; không đổi split, candidate pool đánh giá, metric, baseline hoặc ablation.

![Review preparation](reports/figures/19_moteml_review_preparation.png)

## 7. Ablation Study (EXP-03)

Thực hiện hai thử nghiệm lược bỏ để đánh giá đóng góp của từng thành phần.

**ABL-01 – Loại bỏ đặc trưng văn bản:** Bỏ text encoder và đặc trưng tương đồng diễn giải, chỉ giữ số tiền, ngày và thông tin nghiệp vụ. Thử nghiệm nhằm đánh giá vai trò của văn bản trong việc phân biệt các giao dịch có số tiền gần giống nhau.

**ABL-02 – Loại bỏ hard negative sampling:** Thay chiến lược ưu tiên hard negatives bằng lấy mẫu negative thông thường đã xác minh. Thử nghiệm nhằm đánh giá ảnh hưởng của hard negatives đến chất lượng ranking.

Cả hai thử nghiệm sử dụng cùng split, candidate pool đánh giá và phương pháp tính metric với mô hình đầy đủ.

## 8. Chỉ số đánh giá và các ca khó

### 8.1. Chỉ số đánh giá

| Chỉ số | Mục tiêu |
|---|---|
| NDCG@5 | ≥ 0.65 |
| Recall@5 | ≥ 0.80 |
| Cải thiện NDCG@5 so với baseline mạnh nhất | ≥ 0.05 tuyệt đối |
| MRR | Báo cáo |
| Recall@3 | Báo cáo |
| No-match precision/recall | Báo cáo |
| Candidate generation recall | Báo cáo |
| Coverage, calibration và tỷ lệ abstained | Báo cáo |

NDCG@5 được đề xuất làm metric chính vì bài toán cần đánh giá cả khả năng tìm được nhóm đúng và vị trí của nhóm đó trong danh sách xếp hạng.

Các ngưỡng trên được lấy từ yêu cầu đề bài và chưa phải kết quả thực nghiệm.

Cần phân biệt kết quả ranking trên candidate pool với kết quả end-to-end. Trường hợp có đáp án đúng nhưng candidate generation không tìm được phải được ghi nhận là lỗi end-to-end.

Các context no-match được đánh giá riêng theo định nghĩa đã khóa, không tự gán giá trị NDCG hoặc MRR tùy ý.

Báo cáo CI 95% bằng bootstrap theo context độc lập hoặc nhóm thực thể phù hợp, đồng thời báo cáo khoảng tin cậy của chênh lệch so với baseline và kết quả của ba seed.

Kết quả được phân tích riêng theo nguồn dữ liệu, đối soát một–một, một–nhiều, kích thước nhóm, cold-start, no-match và các ca khó. Mỗi nhóm đánh giá cần ghi rõ số lượng mẫu.

### 8.2. Các ca khó bắt buộc

| Mã | Ca khó | Kết quả mong đợi |
|---|---|---|
| HC-01 | Phí ngân hàng | Nhận diện chênh lệch và cảnh báo hoặc đề xuất theo policy |
| HC-02 | Cùng số tiền khác khách hàng | Không ghép nhầm chỉ vì cùng số tiền |
| HC-03 | Gộp nhiều hóa đơn | Đề xuất đúng nhóm hoặc từ chối khi thiếu căn cứ |
| HC-04 | Sai tiền tệ | Không cho phép áp dụng nhóm sai tiền tệ |
| HC-05 | Chưa có bút toán | Trả no-match/abstained phù hợp, không tạo bút toán giả |

Ngoài các trường hợp riêng lẻ, dự kiến kiểm tra thêm hai tình huống kết hợp:

- Cùng số tiền khác đối tác và sai tiền tệ.
- Gộp nhiều hóa đơn và phát sinh phí ngân hàng.

Hiện tại MoteML đã có dữ liệu hỗ trợ trường hợp gộp nhiều hóa đơn. Những ca khó còn lại cần được xác minh thêm trên hai nguồn dữ liệu.

Các trường hợp trên mới là kế hoạch kiểm thử, chưa phải kết quả đã thực hiện.

### 8.3. Phân tích lỗi và kiểm thử tích hợp

Sau khi đánh giá mô hình, cần phân tích ít nhất 20 lỗi thực tế. Mỗi lỗi ghi context ID, candidate pool, ground truth, kết quả dự đoán, vị trí nhóm đúng, nguyên nhân giả thuyết, phạm vi ảnh hưởng và hướng xử lý.

Thực hiện ít nhất 30 ca kiểm thử tích hợp theo SYS-05, bao gồm luồng thành công, thiếu dữ liệu, cold-start, no-match, score thấp, sai quyền, thay đổi snapshot, retry trùng, model down/timeout/OOM và người dùng chấp nhận hoặc từ chối.

Cần kiểm tra thêm trường hợp hai người thao tác đồng thời, đảm bảo không áp dụng một kết quả đối soát nhiều lần.

### 8.4. Phạm vi đánh giá

Phân biệt Candidate Coverage với Ranking Quality; ghi rõ pool đầy đủ hay lấy mẫu, quy tắc tính metric cho context thiếu tham chiếu. Không loại ca khó để tăng metric.

### 8.5. Fixture nghiệp vụ tuần 2

Đã chuẩn bị 8 fixture minh họa: thanh toán một phần, gộp hóa đơn, phí ngân hàng,
cutoff, cùng tiền khác đối tượng, sai tiền tệ, không có ledger và kết hợp
gộp hóa đơn + phí + cutoff. Chi tiết tại `labeling_guidelines.md` và
`assessment_reports/week2_business_fixtures.csv` trong snapshot ngoài repository.

Fixture đã thực thi: 0. Không tính vào official test, 20 lỗi mô hình hoặc
30 ca kiểm thử tích hợp. Hai tình huống kết hợp tại mục 8.2 vẫn phải kiểm thử.
Theo trao đổi TV3, AI nhận số dư khả dụng tại cutoff, đề xuất nhóm ledger;
ACC-MF-04 xác minh phân bổ, phí, tiền tệ và quyền trước khi kế toán xác nhận.
Schema và chính sách phí/cutoff vẫn là dự thảo.

## 9. Môi trường thực nghiệm và chạy nội bộ

Môi trường khảo sát hiện tại sử dụng Windows, VS Code, Git, PowerShell và Python 3.13.5. Các thư viện khảo sát gồm pandas 3.1.2, NumPy 2.5.5 và Matplotlib 3.11.2.

Virtual environment được tạo riêng bên ngoài repository. Môi trường huấn luyện chính thức sẽ được xác nhận sau khi kiểm tra khả năng tương thích của thư viện và Docker.

| Nội dung | Cấu hình |
|---|---|
| CPU | Chờ xác nhận |
| RAM | Chờ xác nhận |
| GPU/VRAM | Chờ xác nhận |
| Thời gian tối đa mỗi lần train | Chờ chốt G0 |
| Ngân sách tuning | Chờ chốt G0 |
| Latency inference mục tiêu | Chờ chốt G0 |

Toàn bộ quá trình train, inference, embedding và evaluation được thực hiện trên hạ tầng do nhóm vận hành. Không sử dụng các dịch vụ hoặc API mô hình bên thứ ba để thay thế phần học của mô hình, kể cả fallback và model judge.

Khi tích hợp, mô hình được gọi qua service nội bộ và Laravel Queue theo kiến trúc chung của nhóm. Prediction job cần có idempotency, retry, timeout, failed state và model registry kèm version/checksum.

Cần đo thời gian chờ queue và inference p50/p95, RAM/VRAM/CPU, throughput và kích thước mô hình. Khi nguồn dữ liệu hoặc quyền thay đổi, kết quả cũ phải hết hiệu lực. Khi model gặp lỗi, luồng đối soát nghiệp vụ gốc vẫn phải hoạt động.

Việc chạy nội bộ sẽ được kiểm chứng khi nghiệm thu bằng cấu hình mạng và bằng chứng không gọi API bên ngoài.

## 10. Phê duyệt G0

Qua khảo sát, BenchRec và MoteML có khả năng hỗ trợ bài toán đối soát ngân hàng nhưng vẫn còn một số vấn đề cần hoàn thiện trước khi huấn luyện:

- Xác minh giấy phép, ngữ nghĩa nhãn, no-match và cold-start.
- Chốt cutoff, horizon, trạng thái bút toán mở và các ca khó bắt buộc.
- Chốt candidate pool, quy mô dữ liệu, phần cứng và ngân sách thực nghiệm.
- Thống nhất schema tích hợp với ACC-MF-04 và hoàn thiện bằng chứng G1.

Nếu không đủ dữ liệu hợp pháp và phù hợp, nhóm sẽ dừng tại G0 để báo cáo Leader hoặc giảng viên. Không sử dụng tập test toàn dữ liệu tự sinh để thay thế dữ liệu nghiệp vụ và không tự hạ ngưỡng nghiệm thu sau khi mở test.

| Cổng đánh giá | Trạng thái |
|---|---|
| G0 – Chốt bài toán | Pending |
| G1 – Dữ liệu | Chưa hoàn thành |
| G2 – Model | Chưa thực hiện |
| G3 – Tích hợp | Chưa thực hiện |
| G4 – Nghiệm thu | Chưa thực hiện |

### 10.1. Điều kiện chuyển sang G2 — cập nhật v0.5

| Điều kiện | Trạng thái cuối tuần 2 |
|---|---|
| Quyền sử dụng và G0 | PENDING |
| Verified labeled pairs | 0 / 5.000 — NOT_MET |
| Official test contexts | 0 / 100 — NOT_MET |
| Verified hard negative ratio | NOT_MEASURABLE |
| Source-first group split | DRAFT_FEASIBLE; chưa phê duyệt |
| Leakage và independent review | 15 kiểm tra ID không overlap; 1 alias nghi ngờ; chưa review độc lập |
| Manifest v0.5 | 134/134 SHA256 hợp lệ |
| Baseline, model, ablation | NOT_STARTED |

Trước khi train cần khóa giao thức EXP-01: nguồn và phiên bản dataset,
cutoff/horizon, nhãn, split IDs/hashes, pool, feature, metric chính, cách tính
metric end-to-end, ngân sách tuning, seeds và quy tắc abstain. Chỉ fit các
thành phần học từ train; chọn cấu hình trên validation; khóa trước test.
Không mở test để chọn mô hình hoặc thay đổi ngưỡng nghiệm thu.

Minh chứng lịch sử v0.3 (99 file) được giữ nguyên. Manifest v0.4 bổ sung 20 file, tổng 119 file (43 BenchRec, 64 MoteML, 12 assessment reports); verify-only PASS 119/119. Audit G1 kiểm tra 19 file minh chứng đầu vào; trạng thái UPDATE_REQUIRED trong audit là trạng thái trước khi tạo manifest v0.4, không sửa audit lịch sử.

Manifest v0.5 giữ nguyên 119 file của v0.4, bổ sung 13 file minh chứng review và 2 file audit cuối. Kết quả chạy thực tế `--verify-only`: 134/134 PASS, failures = [] (43 BenchRec, 77 MoteML, 14 assessment reports). Audit cuối kiểm tra 41 file minh chứng. `UPDATE_REQUIRED` trong audit phản ánh thời điểm trước cập nhật manifest; không sửa lại báo cáo lịch sử. SHA256 xác nhận tính toàn vẹn file, không xác nhận tính đúng của nhãn hoặc nghiệm thu G1.

Minh chứng hiện hành: `assessment_reports/g1_final_requirement_matrix.csv`, `assessment_reports/g1_final_requirement_summary.json`, các file review tại `MoteML/splits/week2_source_partition/` và [manifest hiện hành](../data/manifest_bank_reconciliation.json).

![G1 requirement status](reports/figures/20_g1_requirement_status.png)

5.000 cặp sau xử lý ambiguity mới chỉ chờ review; verified labels = 0, official test contexts = 0, verified no-match = 0, tỷ lệ verified hard negatives chưa đo được. Tám fixture chưa thực thi. Chưa khóa EXP-01 hoặc bắt đầu G2. Cần Leader/giảng viên xác nhận nguồn và điều kiện nghiệp vụ, hoàn thiện review, tập test độc lập và leakage audit trước khi huấn luyện.
Checksum hợp lệ xác nhận tính toàn vẹn file, không đồng nghĩa G1 đạt.

G0 PENDING, G1 NOT_COMPLETED. Chưa bắt đầu G2.

**Người lập:** Thành viên 4.\
**Ngày lập:** 24/12/2026.\
**Người review:** Leader Accounting.\
**Người phê duyệt:** Chưa xác nhận.\
**Trạng thái:** Pending G0 Approval.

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

### Khóa phạm vi thực nghiệm

MoteML dùng phát triển benchmark; các phân vùng hiện tại đều đã được khảo sát. Không sử dụng 373 draft test như holdout chưa từng tiếp xúc. Baltimore giữ cấu hình hiện tại, không điều chỉnh search dựa trên đáp án rồi báo độc lập. Chưa khóa EXP-01 cho thực nghiệm chính thức; giữ nguyên các ngưỡng RQ-07.


## Bổ sung phạm vi benchmark lịch sử (01/01/2027)

Theo thông tin Như Thảo cung cấp, Leader Phước đã đồng ý hướng benchmark lịch sử MoteML. Cần lưu văn bản/tin nhắn xác nhận phạm vi ngoại lệ DATA-04; chưa kiểm tra trực tiếp minh chứng này. Phạm vi nhãn là khớp chính xác nhóm hóa đơn lịch sử (1) hoặc không giao với nhóm lịch sử (0), không phải kết luận đúng/sai nghiệp vụ. Nhãn chủ quan và đánh giá độc lập không được giả lập.

Audit phạm vi kiểm tra lại ID context, ledger, entity, candidate và 5.000 nhãn train; ngưỡng số lượng và hard negative đề xuất là tiêu chí kỹ thuật benchmark. Tập draft_test 373 context đã được khảo sát, không phải holdout chưa mở; 323 context tìm được nhóm lịch sử, 50 context thiếu nhóm không được gọi là no-match. Currency, open balance, cutoff, alias ngữ nghĩa và no-match chưa xác minh. G0 PENDING, G1 NOT_COMPLETED cho tới khi có nghiệm thu đúng thẩm quyền. Không train trong bước này.

Lệnh mới: `audit_dataset_requirements.py --benchmark-scope --data-root <data-root> --output <data-root>/assessment_reports/G1_benchmark_scope_audit.json`; sau đó `build_dataset_manifest.py --benchmark-scope --data-root <data-root> --output <manifest>` nâng v0.7 lên v0.8 nếu toàn bộ checksum hợp lệ.
