# LABELING GUIDELINES – ACC-AI-01

**Tên chức năng:** Bank Reconciliation Ranking\
**Người phụ trách:** Thành viên 4\
**Phiên bản:** 0.7\
**Ngày lập:** 24/12/2026\
**Ngày cập nhật:** 01/01/2027\
**Trạng thái:** G0 PENDING, G1 NOT_COMPLETED

## 1. Mục đích

Tài liệu này quy định cách xây dựng và kiểm tra nhãn dữ liệu cho chức năng xếp hạng phương án đối soát ngân hàng ACC-AI-01.

Việc gán nhãn được thực hiện dựa trên dữ liệu BenchRec và MoteML, tuân theo ACC-AI-01-RQ-01, RQ-03 và các quy định DATA-02, DATA-03, DATA-04 trong AI_REQUIREMENTS_STANDARD.md.

Mục tiêu là xác định nhóm bút toán đúng và các nhóm ứng viên sai trong từng context để phục vụ quá trình huấn luyện và đánh giá mô hình ranking.

## 2. Đơn vị gán nhãn

Một context gồm một dòng sao kê ngân hàng, thời điểm cutoff và danh sách bút toán còn mở tại thời điểm đối soát.

Mỗi context có thể chứa nhiều nhóm ứng viên. Một nhóm ứng viên có thể gồm một hoặc nhiều bút toán.

Nhãn được xác định trên từng cặp context và candidate group, không gán riêng từng hóa đơn nếu đáp án thực tế là một nhóm nhiều hóa đơn.

## 3. Quy định về nhãn

| Loại nhãn | Định nghĩa |
|---|---|
| Positive | Nhóm ứng viên đúng đã được xác minh |
| Negative | Nhóm ứng viên sai đã được xác minh |
| Hard negative | Nhóm sai nhưng có đặc điểm gần giống nhóm đúng |
| Unknown | Chưa đủ thông tin xác định đúng hoặc sai |
| No-match | Đã xác nhận không có nhóm đối soát đúng trong phạm vi xét |

Hard negative là một trường hợp của negative, còn no-match là trạng thái của toàn bộ context.

Các mẫu unknown được giữ lại để kiểm tra, không tự động chuyển thành negative hoặc sử dụng làm nhãn huấn luyện.

Schema nhãn dự kiến:

| Trường | Giá trị hoặc ý nghĩa |
|---|---|
| context_id | ID ngữ cảnh đối soát |
| candidate_group_id | ID nhóm ứng viên |
| ledger_ids | Danh sách bút toán trong nhóm |
| relevance_label | 1, 0 hoặc null |
| is_hard_negative | true/false/null; null khi chưa xác minh |
| context_status | matched/no_match/unknown |
| label_source | Nguồn xác định nhãn |
| label_reason | Lý do gán nhãn |
| review_status | pending/verified/disputed |
| reviewer_id | Người kiểm tra |
| cutoff | Thời điểm chốt dữ liệu |
| label_version | Phiên bản nhãn |

Trong đó, relevance_label bằng 1 đối với nhóm đúng, bằng 0 đối với nhóm sai đã xác minh và null đối với nhóm chưa đủ căn cứ.

## 4. Quy tắc xác minh theo nguồn và loại nhãn

### 4.1. BenchRec

Ground truth dự kiến được xác định từ các trường matchId, A_allocation và targetAllocation.

Qua khảo sát, một số giá trị A_allocation xuất hiện ở nhiều giao dịch và targetAllocation có thể chứa danh sách nhiều giá trị. Vì vậy, không thể chỉ dựa vào việc hai trường có giá trị giống nhau để xác định nhóm đối soát đúng.

Trước khi gán nhãn cần xác minh ý nghĩa hai phía A/B, cách biểu diễn allocation và quan hệ giữa các giao dịch trong cùng nhóm matchId.

Những trường hợp thiếu allocation, thiếu một phía hoặc chưa xác định được nhóm giao dịch sẽ được đánh dấu unknown để kiểm tra thêm.

### 4.2. MoteML

Tham chiếu lịch sử được xác định dựa trên payment_id và danh sách invoice_ids trong answer_key.csv.

Quá trình kiểm tra gồm:

- Liên kết khoản thanh toán với dòng sao kê và đáp án tương ứng.
- Tìm hóa đơn theo vendor và invoice_id trong cùng khu vực.
- Kiểm tra tổng số tiền, thời gian và trạng thái còn mở của nhóm hóa đơn.

Qua khảo sát ban đầu, có 2485/2486 nhóm khớp tổng số tiền. Một nhóm tại Baton Rouge chưa ánh xạ được hóa đơn trong tuần 1, được đánh dấu INCOMPLETE_GROUND_TRUTH. Audit tuần 2 đã giải quyết trường hợp này bằng chuẩn hóa tên vendor (xem mục 9.1).

Các nhóm khớp tổng tiền vẫn cần kiểm tra điều kiện cutoff và trạng thái hóa đơn trước khi xác nhận nhãn chính thức.

Thông tin vendor và invoice_ids trong answer_key chỉ được dùng để xác định ground truth, không sử dụng làm đặc trưng đầu vào hoặc để đưa riêng đáp án đúng vào candidate pool.

### 4.3. Quy tắc xác minh Positive

Candidate chỉ được xác nhận Positive khi có bằng chứng
phù hợp với các điều kiện áp dụng:

- Đúng context giao dịch.
- Đúng ledger hoặc nhóm ledger.
- Đúng đối tượng nghiệp vụ khi có thông tin.
- Đúng tiền tệ.
- Đúng quy tắc số tiền và làm tròn.
- Đúng số dư mở và lịch sử phân bổ.
- Ledger tồn tại tại cutoff.
- Không sử dụng thông tin phát sinh sau cutoff.
- Không vi phạm điều kiện đối soát đã được phê duyệt.

Khớp số tiền đơn thuần không đủ để xác nhận Positive.

### 4.4. Quy tắc xác minh Negative

Candidate chỉ được xác nhận Negative khi có bằng chứng
cho thấy candidate không phải phương án đối soát hợp lệ.

Các lý do có thể bao gồm:

- Sai đối tượng.
- Sai tiền tệ.
- Sai số tiền theo quy tắc nghiệp vụ.
- Ledger không khả dụng tại cutoff.
- Ledger đã được phân bổ hết.
- Nhóm ledger không phù hợp.

Không sử dụng việc candidate khác tham chiếu lịch sử
làm bằng chứng duy nhất để xác nhận Negative.

Nếu có nhiều phương án hợp lệ hoặc không đủ bằng chứng,
giữ trạng thái chưa xác minh để người kiểm duyệt xử lý.

### 4.5. Quy tắc Hard Negative

Hard Negative phải là một Negative đã được xác minh
nhưng có đặc trưng dễ gây nhầm lẫn.

Ví dụ:

- Cùng số tiền nhưng khác đối tượng.
- Ngày giao dịch gần nhau và mô tả tương tự.
- Nhóm hóa đơn có tổng tiền gần bằng giao dịch.
- Cùng số tiền nhưng khác tiền tệ.
- Ledger có vẻ phù hợp nhưng không còn số dư mở.

Trong khảo sát V2, điều kiện sàng lọc candidate cần
xem xét Hard Negative gồm:

- Candidate không giao nhau với ledger tham chiếu.
- Tham chiếu lịch sử xuất hiện trong candidate pool.
- Chênh lệch số tiền bằng 0; hoặc
- Chênh lệch tương đối không quá 1% và chênh lệch
  ngày không quá 3 ngày.

Đây là quy tắc sàng lọc khảo sát, không phải tiêu chí
gán nhãn Hard Negative chính thức.

| Chỉ tiêu | Kết quả |
|---|---:|
| Negative Review Candidate | 25.117 |
| Hard Negative Review Candidate | 2.033 |
| Tổng Negative cần xem xét | 27.150 |
| Tỷ lệ Hard Negative cần xem xét | Khoảng 7,49% |
| Verified Negative | 0 |
| Verified Hard Negative | 0 |

Tỷ lệ Hard Negative chính thức được tính bằng:

`verified_hard_negative / verified_negative` (mẫu số bao gồm cả hard negative đã xác minh).

Khi chưa có Verified Negative, tỷ lệ này chưa xác định,
không được báo cáo thành 0% hoặc 7,49%.

### 4.6. Quy tắc No-match

No-match là trạng thái ở cấp context, không phải
một nhãn thay thế cho candidate thiếu thông tin.

Chỉ xác nhận No-match khi có đủ bằng chứng cho thấy
không tồn tại phương án đối soát hợp lệ trong phạm vi
snapshot và quy tắc nghiệp vụ được phê duyệt.

Không xác nhận No-match chỉ vì:

- targetAllocation bị thiếu.
- Không tìm thấy tham chiếu trong candidate pool.
- Thiếu một thành viên của nhóm hóa đơn.
- Candidate Generation không sinh được nhóm phù hợp.
- Chưa xác minh số dư mở hoặc cutoff.

BenchRec có 1.235 target chưa xác định.

MoteML có một tham chiếu chưa ánh xạ trong tuần 1; audit tuần 2 đã giải quyết trường hợp này. Đây không phải bằng chứng no-match.

Số context No-match đã xác minh hiện tại bằng 0.

## 5. Cutoff và chống rò rỉ dữ liệu

Cutoff là thời điểm chốt dữ liệu phục vụ đối soát. Các bút toán ứng viên phải tồn tại tại thời điểm này và có số dư còn mở phù hợp.

Thông tin phân bổ hoặc trạng thái đóng phát sinh sau cutoff có thể được sử dụng để xác minh kết quả trong cửa sổ quan sát đã quy định, nhưng không được đưa vào feature của mô hình.

Trong bước khảo sát MoteML, ngày sao kê được sử dụng làm cutoff tạm thời. Horizon xác nhận nhãn và cửa sổ quan sát chính thức vẫn cần được thống nhất tại G0.

Các giao dịch hoặc nhóm đối soát liên quan phải được giữ trong cùng một split. Việc chia dữ liệu được thực hiện trước augmentation, oversampling và các bước học chuẩn hóa dữ liệu.

Không sử dụng nhãn do mô hình tự dự đoán làm ground truth độc lập.

## 6. Quy trình kiểm tra nhãn

Quá trình gán nhãn được thực hiện theo thứ tự kiểm tra dữ liệu nguồn, xác định nhóm ứng viên, đối chiếu đáp án, kiểm tra điều kiện nghiệp vụ và ghi nhận nhãn.

Những mẫu chưa đủ căn cứ được đưa vào danh sách cần review, kèm lý do và thông tin nguồn để có thể kiểm tra lại.

Đối với phần nhãn cần đánh giá chủ quan, tối thiểu 20% mẫu thuộc phần nhãn cần đánh giá chủ quan phải được hai người gán nhãn độc lập theo DATA-02.

Dự kiến thành viên phụ trách ACC-AI-01 thực hiện kiểm tra lần đầu, thành viên phụ trách ACC-MF-04 hoặc người được Leader phân công thực hiện kiểm tra độc lập.

Kết quả review cần ghi số mẫu đồng thuận, số mẫu bất đồng và tỷ lệ đồng thuận. Có thể sử dụng thêm Cohen's Kappa để đánh giá mức độ nhất quán giữa hai người gán nhãn.

Khi có bất đồng, hai người kiểm tra lại dữ liệu nguồn và quy tắc nghiệp vụ. Nếu vẫn chưa đủ căn cứ, mẫu được giữ ở trạng thái unknown hoặc disputed.

Tập test cuối phải có nhãn được xác nhận và không được sửa dựa trên kết quả dự đoán của mô hình.

## 7. Thống kê và tiêu chí hoàn thành

Sau khi xây dựng dataset, cần thống kê các thông tin sau:

| Nội dung | Yêu cầu |
|---|---|
| Contexts độc lập | Tối thiểu 500 |
| Candidate objects | Tối thiểu 2000 |
| Cặp có nhãn | Tối thiểu 5000 |
| Test contexts | Tối thiểu 100 |
| Hard negatives | Tối thiểu 30% tổng negatives |
| No-match và cold-start | Có dữ liệu phù hợp |
| Agreement | Có báo cáo đối với nhãn cần review độc lập |
| Leakage audit | Có kết quả kiểm tra |

Cần báo cáo thêm phân bố positive, negative, hard negative, unknown và no-match theo từng nguồn dữ liệu và từng split.

Mọi mẫu bị loại phải có lý do và giữ dữ liệu gốc để truy vết.

## 8. Kết quả kiểm tra nhãn dự thảo tuần 1

### 8.1. Phân bố trạng thái nhãn dự thảo

| Trạng thái | Số lượng |
|---|---:|
| HISTORICAL_POSITIVE_CANDIDATE | 949 |
| NEGATIVE_REVIEW_CANDIDATE | 25.117 |
| HARD_NEGATIVE_REVIEW_CANDIDATE | 2.033 |
| UNKNOWN_REFERENCE_NOT_IN_POOL | 1.530 |
| UNKNOWN_PARTIAL_REFERENCE | 371 |
| Tổng | 30.000 |

#### HISTORICAL_POSITIVE_CANDIDATE

Candidate có tập ledger trùng với tham chiếu lịch sử
đã được phân giải trong quá trình khảo sát.

Không tự động xác nhận relevance_label = 1.

#### NEGATIVE_REVIEW_CANDIDATE

Candidate khác tham chiếu lịch sử trong context
đã tìm được tham chiếu trong candidate pool.

Cần kiểm tra các khả năng đối soát hợp lệ khác
trước khi xác nhận relevance_label = 0.

#### HARD_NEGATIVE_REVIEW_CANDIDATE

Candidate cần xem xét vì có đặc trưng gần với
giao dịch hoặc nhóm ledger tham chiếu.

Không tự động xác nhận là hard negative chính thức.

#### UNKNOWN_REFERENCE_NOT_IN_POOL

Tham chiếu lịch sử không xuất hiện trong candidate pool.

Không mặc định toàn bộ candidate của context là negative.

#### UNKNOWN_PARTIAL_REFERENCE

Candidate chỉ chứa một phần ledger thuộc tham chiếu
lịch sử hoặc có giao nhau nhưng không trùng hoàn toàn.

Cần xem xét tính đầy đủ của nhóm và các quy tắc phân bổ.

### 8.2. Các trường hợp khó cần kiểm duyệt

| Trường hợp | Bằng chứng khảo sát |
|---|---|
| Phí ngân hàng | Chưa xác minh |
| Cùng tiền, khác đối tượng | 416 candidate BenchRec cần xem xét; 235 nhóm MoteML |
| Gộp hóa đơn | 52 context BenchRec; 642 tham chiếu MoteML |
| Sai tiền tệ | Chưa xác minh |
| Thiếu ledger | Một tham chiếu MoteML không đầy đủ |
| Kết hợp điều kiện khó | 4.632 context BenchRec có nhiều điều kiện cần xem xét |

Các số liệu có đơn vị và phạm vi khác nhau,
không cộng trực tiếp để tính số Hard Negative.

Không tạo nhãn giả để đạt chỉ tiêu số lượng.

### 8.3. Trạng thái nghiệm thu nhãn

| Chỉ tiêu | Kết quả |
|---|---:|
| Candidate khảo sát | 30.000 |
| Verified Positive | 0 |
| Verified Negative | 0 |
| Verified Hard Negative | 0 |
| Tổng Verified Labeled Pairs | 0 |
| Verified No-match Context | 0 |

Chưa đạt yêu cầu tối thiểu 5.000 cặp có nhãn xác minh.

Chưa xác định được tỷ lệ Hard Negative chính thức.

Chưa thực hiện kiểm duyệt độc lập và đo độ đồng thuận
trên tập nhãn chính thức.

G0: PENDING.

G1: NOT_COMPLETED.


## 9. Kết quả kiểm tra nhãn dự thảo tuần 2

### 9.1. Xác minh tính nhất quán tham chiếu MoteML

Audit `audit_moteml_history` kiểm tra ID, ngày, số tiền, liên kết
payment – bank – answer – invoice và việc sử dụng lại hóa đơn.

| Chỉ tiêu | Baton Rouge | Urbana | Tổng |
|---|---:|---:|---:|
| Context | 2.116 | 370 | 2.486 |
| Tham chiếu ánh xạ được | 2.116 | 370 | 2.486 |
| Nhóm khớp tổng tiền | 2.116 | 370 | 2.486 |
| Nhóm cần chuẩn hóa vendor để ánh xạ | 1 | 0 | 1 |
| Tham chiếu chưa ánh xạ | 0 | 0 | 0 |

Chuẩn hóa vendor bằng cách bỏ khoảng trắng đầu/cuối, chuyển chữ hoa,
thu gọn khoảng trắng và chuẩn hóa khoảng trắng quanh ký tự `&`.
Giữ nguyên các hậu tố pháp lý như LLC và INC.

Kiểm tra khóa theo region, vendor chuẩn hóa và invoice_id không phát hiện
trùng khóa sau chuẩn hóa. Không sửa answer key hoặc dữ liệu gốc.

Kết quả 2.486/2.486 chỉ xác nhận tính nhất quán của tham chiếu lịch sử,
không xác nhận currency, open balance, cutoff hoặc nhãn nghiệp vụ.
Kết quả tuần 1 vẫn được giữ để truy vết.

### 9.2. Schema nhãn khảo sát thực tế

File `MoteML/candidate_preparation/draft_candidate_label_audit.csv`:

| Trường | Ý nghĩa |
|---|---|
| source, region | Nguồn và khu vực |
| context_id | ID context |
| candidate_id | ID nhóm ứng viên, liên kết với candidate pool |
| candidate_type | ONE_TO_ONE hoặc ONE_TO_MANY |
| draft_reference_label | Nhãn tham chiếu khảo sát, không phải nhãn chính thức |
| draft_label_status | Trạng thái nhãn dự thảo |
| historical_reference_overlap | Thông tin giao nhau với tham chiếu |
| hard_negative_candidate | Cờ sàng lọc hard negative |
| review_status | Trạng thái kiểm duyệt |
| relevance_label | Để trống khi chưa xác minh |
| is_hard_negative | Để trống khi chưa xác minh |

Schema này phục vụ khảo sát, chưa thay thế schema nhãn chính thức ở mục 3.
Các trường reviewer, lý do xác minh và phiên bản nhãn cần được hoàn thiện
trước khi sử dụng dataset chính thức.

Candidate generation không đọc answer key. Tham chiếu chỉ được đối chiếu
sau khi candidate pool đã được tạo.

### 9.3. Phân bố nhãn dự thảo MoteML

| Trạng thái | Số candidate |
|---|---:|
| HISTORICAL_POSITIVE_CANDIDATE | 2.103 |
| NEGATIVE_REVIEW_CANDIDATE | 53.286 |
| HARD_NEGATIVE_REVIEW_CANDIDATE | 4.364 |
| UNKNOWN_REFERENCE_NOT_IN_POOL | 11.423 |
| UNKNOWN_PARTIAL_REFERENCE | 2.436 |
| Tổng | 73.612 |

Có 2.103/2.486 context tìm thấy tham chiếu lịch sử trong pool
(84,59%). Còn 383 context không tìm thấy tham chiếu đầy đủ.

Nhóm trùng tập ledger tham chiếu được đánh dấu historical positive.
Nhóm giao nhau nhưng không trùng hoàn toàn được giữ ở trạng thái unknown.
Khi tham chiếu không xuất hiện trong pool, không mặc định các nhóm còn lại
là negative. Các candidate không giao nhau trong context có tham chiếu
được tìm thấy chỉ là đối tượng cần review.

![Phân bố nhãn dự thảo MoteML](reports/figures/14_moteml_draft_labels.png)

### 9.4. Hard negative review

Giữ quy tắc sàng lọc tại mục 4.5: khớp số tiền tuyệt đối hoặc
chênh lệch tương đối không quá 1% đồng thời chênh lệch ngày không quá 3 ngày,
trên các candidate đủ điều kiện review.

| Chỉ tiêu | Kết quả |
|---|---:|
| Negative review thông thường | 53.286 |
| Hard negative review | 4.364 |
| Tổng negative cần review | 57.650 |
| Hard negative khớp số tiền | 3.312 |
| Hard negative gần số tiền | 1.052 |
| Context có hard negative review | 1.028 |
| Tỷ lệ hard negative dự thảo | 7,5698% |
| Verified negative | 0 |
| Verified hard negative | 0 |
| Tỷ lệ hard negative chính thức | Chưa xác định |

Tỷ lệ dự thảo = 4.364 / 57.650 × 100%.
Không resampling hoặc đổi quy tắc sàng lọc để đạt ngưỡng 30%.

![Hard negative review MoteML](reports/figures/15_moteml_hard_negative_review.png)

### 9.5. Fixture nghiệp vụ và nguyên tắc review

Tám fixture minh họa được lưu ngoài repository trong
`assessment_reports/week2_business_fixtures.csv`.

| Fixture | Tình huống | Điều kiện cần kiểm tra |
|---|---|---|
| F01 | Thanh toán một phần: 10 triệu, đã trả 6 triệu | Số dư khả dụng 4 triệu tại cutoff |
| F02 | Gộp hóa đơn 2 triệu và 3 triệu | Tổng phân bổ 5 triệu, không trùng ledger |
| F03 | Hóa đơn 5 triệu và phí 11 nghìn | Phân biệt tiền phân bổ và phí; chờ chính sách |
| F04 | Ledger trước và sau cutoff | Không dùng ledger chưa khả dụng |
| F05 | Cùng số tiền, khác đối tượng | Kiểm tra đối tác, không chỉ so số tiền |
| F06 | Sai tiền tệ | Không coi cùng trị số là khớp |
| F07 | Không có ledger phù hợp | Chỉ xác nhận no-match khi phạm vi đủ bằng chứng |
| F08 | Gộp hóa đơn, phí và cutoff | Kiểm tra đồng thời các điều kiện nghiệp vụ |

Các ví dụ tiền VND chỉ dùng để minh họa nghiệp vụ dự kiến theo trao đổi
với TV3. Schema, chính sách phí và cutoff chính thức chưa được phê duyệt.
AI chỉ đề xuất; ACC-MF-04 kiểm tra độc lập và kế toán xác nhận.

Fixture đã chuẩn bị: 8. Fixture đã thực thi: 0.
Không tính fixture vào verified labels hoặc official test.

Candidate pool MoteML hiện loại 32 dòng hóa đơn có recorded amount âm
khỏi phạm vi sinh ứng viên; 18 context có tham chiếu chứa hóa đơn âm
không tìm thấy nhóm tham chiếu. Không kết luận các dòng âm là dữ liệu sai
hoặc các context này là no-match.

### 9.6. Quy trình xác minh nhãn tiếp theo

Sau khi thống nhất quyền sử dụng, snapshot, cutoff, horizon và quy tắc
nghiệp vụ tại G0:

1. Xác định phạm vi dữ liệu và candidate pool được phép review.
2. Đối chiếu tham chiếu, đối tượng, tiền tệ, số dư còn mở và phân bổ.
3. Ghi nhãn 1 hoặc 0 chỉ khi đủ bằng chứng; giữ null nếu chưa xác định.
4. Thực hiện review độc lập tối thiểu 20% phần nhãn cần đánh giá chủ quan;
   ghi số mẫu, đồng thuận, bất đồng và kết quả phân xử.
5. Xác nhận no-match ở cấp context và kiểm tra các lát dữ liệu cold-start.
6. Khóa phiên bản nhãn và tập test độc lập trước huấn luyện; không sửa
   nhãn test dựa trên dự đoán mô hình.

Không ghi nhận người review hoặc kết quả đồng thuận khi chưa thực hiện.
Quy trình này là kế hoạch, chưa phải bằng chứng đã hoàn thành.

### 9.7. Group split và điều kiện sử dụng nhãn

Strict group split tuần 2 liên kết context theo đối tượng, reference ledger
và candidate ledger. Toàn bộ 2.486 context thuộc một connected component.

| Split | Context |
|---|---:|
| Draft Train | 2.486 |
| Draft Validation | 0 |
| Draft Test | 0 |

21 phép kiểm tra không phát hiện ID giao nhau, nhưng hai tập rỗng khiến
kết quả không chứng minh được tính độc lập. Không dùng bản chia này để
huấn luyện hoặc đánh giá chính thức.

Hướng đề xuất là xác định phân vùng nguồn và quy tắc candidate pool
trước khi sinh candidate riêng cho từng tập, không điều chỉnh theo đáp án
để làm đẹp kết quả. Entity aliases và duplicate/paraphrase vẫn cần audit.

## 10. Trạng thái nghiệm thu trước phân vùng nguồn — minh chứng lịch sử

| Chỉ tiêu | Kết quả tuần 2 | Trạng thái |
|---|---|---|
| Verified labeled pairs | 0 / tối thiểu 5.000 | NOT_MET |
| Official test contexts | 0 / tối thiểu 100 | NOT_MET |
| Verified hard negative ratio | Chưa xác định / tối thiểu 30% | NOT_MEASURABLE |
| Verified no-match | 0 | NOT_VERIFIED |
| Independent review và agreement | Chưa thực hiện | NOT_VERIFIED |
| Strict group split | Một connected component | BLOCKED |
| Manifest v0.3 | 99/99 checksum hợp lệ | VERIFIED |

Minh chứng: `MoteML/reports/payment_history_audit.json`,
`MoteML/reports/candidate_coverage_summary.json`,
`assessment_reports/week2_hard_case_summary.json`,
`MoteML/splits/week2_strict/split_metadata.json` và
`assessment_reports/week2_dataset_requirement_matrix.csv`.

Các file dữ liệu và minh chứng chi tiết nằm trong snapshot ngoài repository.
Manifest v0.3 là snapshot lịch sử; xem manifest v0.5 tại mục 12.

**G0: PENDING. G1: NOT_COMPLETED.**

Chưa huấn luyện, chưa chạy baseline chính thức và chưa tích hợp ACC-MF-04.


## 11. Cập nhật chuẩn bị nghiệm thu G1 — tuần 2

### 11.1. Phân vùng nguồn trước khi sinh candidate

Strict split ở mục 9.7 được giữ làm minh chứng lịch sử. Phương án mới
phân vùng context và ledger theo nhóm đối tượng liên quan trước khi sinh
candidate riêng trong từng split và khu vực. Seed 42, mục tiêu 70/15/15.

Khóa tra cứu hóa đơn vẫn giữ nguyên quy tắc tại mục 9.1. Riêng việc nhóm
thực thể sử dụng thêm chuẩn hóa dấu câu và hậu tố pháp nhân để giảm nguy cơ
alias nằm ở nhiều tập. Đây là quy tắc nhóm bảo thủ, không phải xác minh danh tính.
Tham chiếu lịch sử được dùng để giữ các thực thể liên quan trong cùng phân vùng,
không đưa đáp án vào feature hoặc trực tiếp chèn nhóm đúng vào pool.

| Split | Context | Ledger nguồn | Candidate |
|---|---:|---:|---:|
| Draft train | 1.740 | 3.456 | 51.444 |
| Draft validation | 373 | 1.459 | 11.098 |
| Draft test | 373 | 805 | 10.973 |
| Tổng | 2.486 | 5.720 | 73.515 |

Có 1.112 nhóm liên kết sau xử lý alias, nhóm lớn nhất gồm 41 context.
12 kiểm tra overlap phân vùng nguồn và 3 kiểm tra overlap candidate ledger
không phát hiện ID giao nhau. Đây là split dự thảo khả thi, chưa phải split
độc lập chính thức. Toàn bộ 2.486 context đã được khảo sát trước đó.

### 11.2. Nhãn dự thảo sau phân vùng

| Trạng thái | Train | Validation | Test | Tổng |
|---|---:|---:|---:|---:|
| HISTORICAL_POSITIVE_CANDIDATE | 1.471 | 319 | 323 | 2.113 |
| NEGATIVE_REVIEW_CANDIDATE | 38.013 | 8.539 | 8.474 | 55.026 |
| HARD_NEGATIVE_REVIEW_CANDIDATE | 2.114 | 196 | 334 | 2.644 |
| UNKNOWN_REFERENCE_NOT_IN_POOL | 8.001 | 1.620 | 1.487 | 11.108 |
| UNKNOWN_PARTIAL_REFERENCE | 1.845 | 424 | 355 | 2.624 |
| Tổng | 51.444 | 11.098 | 10.973 | 73.515 |

Reference coverage = 2.113/2.486 (85,00%). Còn 373 context không tìm thấy
tham chiếu đầy đủ; không chuyển các context này thành no-match.
Tỷ lệ hard negative dự thảo toàn pool = 2.644/57.670 (4,5847%).
Các trường relevance_label và is_hard_negative vẫn chưa được xác minh.
Quy tắc sàng lọc tại mục 4.5 không thay đổi.

### 11.3. Danh sách 5.000 mẫu ban đầu (v0.4)

Chạy `audit_hard_cases.py --prepare-review --seed 42 --data-root $d`
sau khi tạo và audit candidate pool phân vùng. Chỉ chọn từ draft train.

| Loại mẫu dự thảo | Số lượng |
|---|---:|
| Historical positive | 1.462 |
| Negative review thông thường | 2.038 |
| Hard negative review | 1.500 |
| Tổng | 5.000 |

Danh sách gồm 1.470 context. Tỷ lệ hard negative dự kiến trong nhóm
negative được chọn = 1.500/3.538 (42,3968%). Đây là lựa chọn có chủ đích
để ưu tiên kiểm duyệt, không đại diện cho phân bố toàn pool và không phải
tỷ lệ hard negative đã xác minh. Không resampling validation/test.
Không tính 5.000 mẫu chờ review thành 5.000 verified labeled pairs.

Xem biểu đồ so sánh trước/sau tại mục 12.

### 11.4. Quy trình kiểm duyệt đề xuất

1. Chờ xác nhận G0 về quyền sử dụng, quy tắc nghiệp vụ, cutoff, horizon
   và mức độ chấp nhận tham chiếu benchmark làm bằng chứng.
2. Giữ nguyên queue và selection key gốc đã kiểm tra checksum. Tạo bản
   làm việc riêng ngoài repository, liên kết bằng ID context/candidate.
3. Người review kiểm tra bằng chứng theo mục 4; ghi nhãn 1, 0 hoặc null,
   lý do, nguồn bằng chứng, người review và phiên bản nhãn. Không tự động
   sao chép trạng thái sàng lọc thành nhãn chính thức.
4. Người thứ hai review độc lập ít nhất 20% phần nhãn cần đánh giá chủ quan,
   không xem quyết định của người thứ nhất trước khi ghi kết quả. Nếu toàn
   bộ 5.000 mẫu thuộc phần chủ quan thì tối thiểu 1.000 mẫu cần review kép.
   Việc lập kế hoạch cuối tuần 2 chọn bảo thủ 1.000 mẫu trong toàn bộ queue (xem mục 12).
5. Báo cáo số mẫu review kép, đồng thuận, bất đồng, tỷ lệ đồng thuận và
   kết quả phân xử. Giữ unknown/disputed nếu bằng chứng chưa đủ.
6. Kiểm tra lại số lượng nhãn hợp lệ và tỷ lệ hard negative trên toàn bộ
   negative đã xác minh. Nếu chưa đạt ngưỡng, báo cáo thiếu hụt; không
   đổi nhãn hoặc bỏ negative hợp lệ chỉ để đạt tỷ lệ.
7. Xác lập tập test độc lập có nhãn được con người xác nhận, có no-match
   và cold-start phù hợp; khóa protocol trước huấn luyện. Queue train
   không thay thế quy trình xác nhận test.

Các bước trên là kế hoạch, chưa có người review được xác nhận, chưa có
kết quả đồng thuận hoặc phân xử. Schema nhãn chính thức vẫn theo mục 3;
không khẳng định mọi trường review đã có sẵn trong CSV hiện tại.

### 11.5. Leakage và giới hạn sử dụng

Extended leakage screening ghi nhận một cặp tên tương tự chưa phân giải
(BARRIERE CONSTRUCTION CO LLC và BARRISTER CONSTRUCTION LLC, 0,9302).
Không tự kết luận hai tên là cùng thực thể. Giữ cờ review và bản chia dự thảo.
Không phát hiện duplicate signature chính xác hoặc gần đúng trong phạm vi
sàng lọc cùng số tiền, ngày trong ba ngày và độ tương tự tên/văn bản 0,90.
Kết quả này không chứng minh đã hoàn tất kiểm tra paraphrase ngữ nghĩa.

Currency, open balance, cutoff chính thức và quyền sử dụng vẫn chưa xác minh
đầy đủ. Tám fixture nghiệp vụ chưa thực thi. Không có verified no-match.
Không dùng split hoặc queue này để huấn luyện chính thức khi G1 chưa đạt.

### 11.6. Minh chứng và trạng thái v0.4 (lịch sử)

Các đường dẫn dưới đây tính từ thư mục datasets_week2 ngoài repository:

- `MoteML/splits/week2_source_partition/candidates/draft_candidate_label_audit.csv`
- `MoteML/splits/week2_source_partition/review_preparation/train_review_queue.csv`
- `MoteML/splits/week2_source_partition/review_preparation/train_selection_key.csv`
- `MoteML/splits/week2_source_partition/review_preparation/review_preparation_summary.json`
- `MoteML/splits/week2_source_partition/extended_leakage_audit/extended_leakage_summary.json`
- `assessment_reports/g1_dataset_requirement_matrix.csv`
- `assessment_reports/g1_dataset_requirement_summary.json`

| Chỉ tiêu | Kết quả v0.4 | Trạng thái |
|---|---|---|
| Verified labeled pairs | 0 / 5.000 tối thiểu | NOT_MET |
| Official test contexts | 0 / 100 tối thiểu | NOT_MET |
| Verified hard negative ratio | Chưa đo được | NOT_MEASURABLE |
| Independent review và agreement | Chưa thực hiện | NOT_VERIFIED |
| Verified no-match | 0 | NOT_VERIFIED |
| Source-first group split | 1.112 nhóm | DRAFT_FEASIBLE |
| Leakage | 15 kiểm tra ID; 1 alias chưa phân giải | PARTIAL_CHECKS_PASSED |
| Manifest v0.4 | 119/119 checksum hợp lệ | VERIFIED |

Manifest v0.4 bảo toàn 99 file
minh chứng trước đó và bổ sung 20 file. Bản phân vùng trước xử lý alias
được lưu riêng, không thuộc inventory hiện hành. Checksum xác nhận tính
toàn vẹn file, không xác nhận tính đúng nghiệp vụ của nhãn.

**G0: PENDING. G1: NOT_COMPLETED.** Chưa huấn luyện, chưa chạy baseline
chính thức, chưa tích hợp ACC-MF-04.


## 12. Xử lý ambiguity và kiểm duyệt độc lập (v0.5)

Đối chiếu 5.000 cặp với dữ liệu nguồn cho thấy 1.462 cặp trùng chính xác tập ledger tham chiếu và 3.538 cặp không giao với tham chiếu. Trong số này, 318 cặp cùng vendor và cùng tổng tiền được giữ riêng để tránh gán âm khi còn mơ hồ. Thay bằng 318 negative review thông thường từ draft train, không thay đổi pool hoặc validation/test. Còn 148 cặp cùng vendor nhưng khác tổng tiền vẫn cần review.

| Loại mẫu dự thảo | Trước xử lý | Sau xử lý |
|---|---:|---:|
| Historical positive | 1.462 | 1.462 |
| Hard negative review | 1.500 | 1.182 |
| Negative review thông thường | 2.038 | 2.356 |
| Tổng | 5.000 | 5.000 |
| Tỷ lệ hard negative trên mẫu âm dự kiến | 42,3968% | 33,4087% |

Queue cuối gồm 1.470 context train. 318 mẫu giữ riêng không phải nhãn negative đã xác minh. Tỷ lệ toàn pool vẫn là 4,5847%; tỷ lệ chính thức chưa đo được. Đã chuẩn bị phiếu review lần một cho 5.000 cặp và phiếu review độc lập cho 1.000 cặp (20%, seed 42), coi toàn bộ queue là có khả năng cần đánh giá chủ quan để lập kế hoạch bảo thủ. Phiếu không chứa selection key hoặc đáp án lịch sử. Audit phiếu trống: 0 review thực tế, 0 cặp review kép, agreement và Cohen’s Kappa = null, 0 nhãn xác minh. Không giả định rằng chuẩn bị phiếu đồng nghĩa đã review.

### 12.1. Cách điền và kiểm tra phiếu

Dùng bản sao riêng của reviewer1/reviewer2 template, giữ nguyên ID và bằng chứng nguồn. Điền reviewer_id thực tế, relevance_label `1`, `0` hoặc `UNKNOWN`, review_note có lý do. Với label `0`, hard flag là `0` hoặc `1`; với label `1` hard flag là `0`; với `UNKNOWN` để trống hard flag. Phiếu chưa review để trống cả bốn trường. Hai người review độc lập, không chia sẻ selection key hoặc quyết định trước khi nộp. Người phân xử khác hai người review của cặp bất đồng; không ép quyết định khi thiếu bằng chứng.

Audit tính tỷ lệ đồng thuận và Cohen’s Kappa trên các cặp có hai quyết định, hard-negative agreement chỉ trên cặp cả hai cùng gán âm. Nếu không có cặp review, trả null. Kết quả quyết định benchmark không tự chuyển thành nhãn nghiệp vụ chính thức. Audit phiếu trống đã chạy; chưa kiểm thử đầy đủ các trường hợp có nhãn trên máy thực tế.

![Review preparation](reports/figures/19_moteml_review_preparation.png)

Các minh chứng bổ sung nằm ngoài repository, dưới `MoteML/splits/week2_source_partition/`:

- `review_evidence/`: `train_source_evidence.csv`, `source_evidence_summary.json`.
- `ambiguity_review/`: `train_review_queue.csv`, `train_selection_key.csv`, `train_source_evidence.csv`, `held_ambiguity_queue.csv`, `ambiguity_review_summary.json`.
- `independent_review/`: `reviewer1_template.csv`, `reviewer2_template.csv`, `double_review_ids.csv`, `adjudication_template.csv`, `review_plan.json`, `pending_review_audit.json`.

Audit cuối: `assessment_reports/g1_final_requirement_matrix.csv` và `assessment_reports/g1_final_requirement_summary.json`.

Manifest v0.5 giữ nguyên 119 file của v0.4, bổ sung 13 file minh chứng review và 2 file audit cuối. Kết quả chạy thực tế `--verify-only`: 134/134 PASS, failures = [] (43 BenchRec, 77 MoteML, 14 assessment reports). Audit cuối kiểm tra 41 file minh chứng. `UPDATE_REQUIRED` trong audit phản ánh thời điểm trước cập nhật manifest; không sửa lại báo cáo lịch sử. SHA256 xác nhận tính toàn vẹn file, không xác nhận tính đúng của nhãn hoặc nghiệm thu G1.

Verified labels = 0; official test = 0; verified no-match = 0. G0 PENDING, G1 NOT_COMPLETED.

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

### Quy tắc nhãn benchmark

Nhãn 1: tập ID hóa đơn trùng chính xác nhóm công bố. Nhãn 0: không giao với nhóm công bố (không đồng nghĩa âm nghiệp vụ). Giao một phần hoặc thiếu căn cứ: UNKNOWN. Không dùng nhãn tự động hoặc bảng gợi ý làm kết quả blind review. Không ghi reviewer_id giả, không tính agreement từ hai bản sao cùng quy tắc.


## Bổ sung phạm vi benchmark lịch sử (01/01/2027)

Theo thông tin Như Thảo cung cấp, Leader Phước đã đồng ý hướng benchmark lịch sử MoteML. Cần lưu văn bản/tin nhắn xác nhận phạm vi ngoại lệ DATA-04; chưa kiểm tra trực tiếp minh chứng này. Phạm vi nhãn là khớp chính xác nhóm hóa đơn lịch sử (1) hoặc không giao với nhóm lịch sử (0), không phải kết luận đúng/sai nghiệp vụ. Nhãn chủ quan và đánh giá độc lập không được giả lập.

Audit phạm vi kiểm tra lại ID context, ledger, entity, candidate và 5.000 nhãn train; ngưỡng số lượng và hard negative đề xuất là tiêu chí kỹ thuật benchmark. Tập draft_test 373 context đã được khảo sát, không phải holdout chưa mở; 323 context tìm được nhóm lịch sử, 50 context thiếu nhóm không được gọi là no-match. Currency, open balance, cutoff, alias ngữ nghĩa và no-match chưa xác minh. G0 PENDING, G1 NOT_COMPLETED cho tới khi có nghiệm thu đúng thẩm quyền. Không train trong bước này.

Lệnh mới: `audit_dataset_requirements.py --benchmark-scope --data-root <data-root> --output <data-root>/assessment_reports/G1_benchmark_scope_audit.json`; sau đó `build_dataset_manifest.py --benchmark-scope --data-root <data-root> --output <manifest>` nâng v0.7 lên v0.8 nếu toàn bộ checksum hợp lệ.
