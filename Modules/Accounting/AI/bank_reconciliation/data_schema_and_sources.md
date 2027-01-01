# DATA SCHEMA AND SOURCES – ACC-AI-01

**Tên chức năng:** Xếp hạng phương án đối soát ngân hàng (Bank Reconciliation Ranking)\
**Module:** Accounting\
**Người phụ trách:** Thành viên 4\
**Truy vết:** ACC-FR-06 → ACC-MF-06 → ACC-AC-06\
**Phiên bản:** 0.7\
**Ngày lập:** 24/12/2026\
**Cập nhật:** 01/01/2027\
**Trạng thái:** G0 PENDING, G1 NOT_COMPLETED

## 1. Mục tiêu và phạm vi

Chức năng ACC-AI-01 được xây dựng nhằm hỗ trợ kế toán tìm kiếm và xếp hạng các phương án đối soát giữa dòng sao kê ngân hàng và các bút toán còn mở trong hệ thống ERP.Core.

Dựa trên thông tin số tiền, ngày giao dịch, tiền tệ và diễn giải, mô hình sẽ đánh giá mức độ phù hợp của từng nhóm ứng viên, sau đó trả về tối đa ba phương án để kế toán xem xét.

Phạm vi thực hiện gồm:

- Đối soát một–một và một–nhiều có giới hạn.
- Xếp hạng ứng viên và giải thích kết quả dựa trên dữ liệu.
- Từ chối đề xuất khi không đủ thông tin hoặc không có phương án phù hợp.

Kết quả AI được tích hợp vào ACC-MF-04 dưới dạng đề nghị đối soát. Việc xác nhận và áp dụng kết quả vẫn do kế toán thực hiện sau khi kiểm tra số dư, tiền tệ, quyền và phiên bản dữ liệu.

Tài liệu được xây dựng dựa trên mục 13.1 trong `Modules/Accounting/REQUIREMENTS.md` và các quy định DATA-01 đến DATA-04 trong `AI_REQUIREMENTS_STANDARD.md`.

Tham khảo nghiệp vụ: Microsoft Dynamics 365 Business Central – Reconcile bank accounts with Copilot.

https://learn.microsoft.com/en-us/dynamics365/business-central/bank-reconciliation-with-copilot

## 2. Nguồn dữ liệu

Sau khi khảo sát các bộ dữ liệu liên quan đến bài toán đối soát ngân hàng, nhóm lựa chọn BenchRec làm nguồn chính và MoteML làm nguồn bổ sung.

### 2.1. BenchRec Real-world Cash Reconciliation Dataset

Nguồn: https://www.kaggle.com/datasets/benchmarkteam/benchrec-real-world-cash-reconciliation-dataset/data

Phiên bản: v1.0.

BenchRec cung cấp dữ liệu giao dịch đối soát thực tế đã được xử lý nhằm bảo mật thông tin. Dataset có các trường liên quan đến số tiền, ngày giao dịch, tiền tệ, diễn giải và thông tin phân bổ.

Các file được sử dụng để khảo sát:

- `BenchRec_cash_v1.0_train.csv`
- `BenchRec_cash_v1.0_eval.csv`
- `BenchRec_cash_v1.0_solution.csv`

Các file kết quả dự đoán có sẵn từ bên ngoài
không được sử dụng làm ground truth hoặc đầu
vào thực nghiệm.

BenchRec được chọn làm nguồn chính vì có số lượng giao dịch lớn và nhiều dạng nhóm đối soát khác nhau. Tuy nhiên, giấy phép sử dụng, ý nghĩa chính xác của hai phía A/B và cách biểu diễn allocation vẫn cần được xác minh trước khi huấn luyện.

#### 2.1.1. Giấy phép và quyền sử dụng dữ liệu BenchRec

| Thuộc tính | Nội dung |
|---|---|
| Tên bộ dữ liệu | BenchRec – Real-World Cash Reconciliation Dataset |
| Phiên bản | BenchRec Cash v1.0 |
| Nguồn phân phối | Kaggle – BenchmarkTeam |
| Giấy phép ghi nhận từ Kaggle | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| Đường dẫn giấy phép | https://creativecommons.org/licenses/by/4.0/ |
| Mục đích sử dụng | Nghiên cứu và thực nghiệm chức năng đối soát ngân hàng |
| Trạng thái xác minh | Đã ghi nhận CC BY 4.0; chờ xác nhận đầy đủ phạm vi sử dụng tại G0 |

Theo CC BY 4.0, người sử dụng được phép sao chép, chia sẻ, chuyển đổi và xây dựng sản phẩm dựa trên dữ liệu được cấp phép, với điều kiện ghi nhận nguồn, cung cấp đường dẫn giấy phép và ghi rõ những thay đổi đã thực hiện.

Trong phạm vi đồ án, dữ liệu được xử lý thông qua các bước:

- Khảo sát cấu trúc và chất lượng dữ liệu.
- Kiểm tra giá trị thiếu và dữ liệu trùng lặp.
- Làm sạch và chuẩn hóa dữ liệu.
- Phân tách giao dịch và dữ liệu tham chiếu.
- Phân tích thống kê và trực quan hóa.
- Phân loại trạng thái tham chiếu.
- Chuẩn bị phương án chia tập thực nghiệm.

Dữ liệu gốc được lưu riêng biệt với dữ liệu đã xử lý. Nhánh cá nhân hiện có 11 CSV gốc từ tuần 1. Dữ liệu xử lý, nhãn và split IDs được lưu ngoài repository; không bổ sung dữ liệu khi chưa xác nhận quyền sử dụng phù hợp.

Việc sử dụng dataset chính thức cần được xác minh về quyền sử dụng, chất lượng dữ liệu và phê duyệt tại G0.

### 2.2. MoteML Match Payment Benchmark

Nguồn: https://huggingface.co/datasets/moteml/match-payment-bench

Phần MoteML được chọn để khảo sát lấy từ các sổ đăng ký thanh toán công khai của chính quyền Mỹ tại hai khu vực:

- Baton Rouge – Open Checkbook: https://data.brla.gov/d/7qhq-wwsg
- Urbana – Open Expenditures: https://illinois-edp.data.socrata.com/d/p34w-i7rn

Theo tài liệu SOURCE.txt, dữ liệu được lấy gần nhất vào ngày 08/12/2026. Nguồn dữ liệu gốc được công bố là Public Domain. Dataset trên Hugging Face khai báo giấy phép `public-domain-and-cc-by`, tuy nhiên phiên bản CC BY cụ thể cần được xác minh thêm.

Mỗi khu vực có các file sau:

| File | Nội dung |
|---|---|
| payments.csv | Thông tin thanh toán gốc |
| payments_bank.csv | Dòng sao kê được tái dựng |
| open_invoices.csv | Danh sách hóa đơn |
| answer_key.csv | Đáp án liên kết thanh toán với hóa đơn |
| SOURCE.txt | Thông tin nguồn dữ liệu |

MoteML được sử dụng để bổ sung thông tin nhà cung cấp, hóa đơn và các trường hợp một khoản thanh toán liên quan đến nhiều hóa đơn.

Dữ liệu thanh toán được lấy từ nguồn công khai thực tế, nhưng diễn giải sao kê và trạng thái hóa đơn mở được tái dựng. Vì vậy, không xem toàn bộ dataset là sao kê ngân hàng thực tế nguyên bản.

## 3. Kết quả khảo sát dữ liệu

### 3.1. BenchRec

Nhóm sử dụng Python và pandas để kiểm tra cấu trúc dữ liệu, giá trị thiếu, ID giao dịch và các nhóm đối soát.

| Nội dung | Train | Eval |
|---|---:|---:|
| Tổng số dòng | 149854 | 69171 |
| Giao dịch phía A | 80879 | 37123 |
| Giao dịch phía B | 68975 | 32048 |
| ID A trùng | 0 | 0 |
| ID B trùng | 0 | 0 |

Tổng số dòng giao dịch của hai tập là 219025. Qua kiểm tra ban đầu, không phát hiện ID giao dịch cùng phía bị trùng giữa Train và Eval.

Phân bố nhóm đối soát trong tập Train:

| Loại nhóm | Số lượng |
|---|---:|
| Một A – Một B | 47024 |
| Một A – Nhiều B | 334 |
| Nhiều A – Một B | 1164 |
| Nhiều A – Nhiều B | 3458 |
| Nhóm thiếu một phía | 4094 |
| Tổng | 56074 |

Kết quả kiểm tra nhãn allocation:

| Nội dung | Train | Eval |
|---|---:|---:|
| B có targetAllocation | 67740 | 31836 |
| B thiếu targetAllocation | 1235 | 212 |
| Allocation khớp chính xác với một A | 37678 | 15997 |
| Allocation khớp chính xác với nhiều A | 23384 | 14060 |
| Chưa khớp chính xác allocation | 6678 | 1779 |

Tập Eval có 32048 giao dịch B liên kết được với file Solution.

Qua khảo sát, nhóm nhận thấy `A_allocation` không phải khóa duy nhất và một số nhãn `targetAllocation` chứa nhiều giá trị. Do đó, cần xác minh thêm cách liên kết nhãn với từng giao dịch trước khi xây dựng ground truth.

Các nhóm thiếu một phía hoặc thiếu allocation không được mặc định là no-match. Việc không phát hiện ID trùng cũng chưa đủ để kết luận dữ liệu hoàn toàn không có leakage.

### 3.2. MoteML — khảo sát tuần 1

| Nội dung | Baton Rouge | Urbana | Tổng |
|---|---:|---:|---:|
| Khoản thanh toán | 2116 | 370 | 2486 |
| Dòng sao kê | 2116 | 370 | 2486 |
| Bản ghi hóa đơn | 5165 | 555 | 5720 |
| Bản ghi đáp án | 2116 | 370 | 2486 |

Không phát hiện giá trị thiếu hoặc dòng trùng hoàn toàn trong tám file CSV đã khảo sát.

Phân bố số lượng hóa đơn trong từng nhóm đối soát:

| Loại nhóm | Baton Rouge | Urbana | Tổng |
|---|---:|---:|---:|
| Một hóa đơn | 1558 | 286 | 1844 |
| Hai đến năm hóa đơn | 410 | 76 | 486 |
| Từ sáu hóa đơn trở lên | 148 | 8 | 156 |

Dataset có 642 nhóm thanh toán nhiều hóa đơn, chiếm khoảng 25,82% tổng số khoản thanh toán. Nhóm lớn nhất có 106 hóa đơn.

Sau khi kiểm tra liên kết giữa khoản thanh toán, đáp án và hóa đơn, kết quả thu được như sau:

| Nội dung | Baton Rouge | Urbana |
|---|---:|---:|
| Nhóm khớp tổng tiền | 2115 | 370 |
| Nhóm lệch tổng tiền | 0 | 0 |
| Nhóm thiếu hóa đơn | 1 | 0 |
| Trùng khóa vendor + invoice_id | 0 | 0 |
| Phát hiện hóa đơn sau cutoff tạm thời | 0 | 0 |
| Sao kê lệch số tiền gốc | 0 | 0 |

Có 2485/2486 nhóm khớp tổng số tiền, tương đương khoảng 99,96%. Đây là kết quả kiểm tra tính nhất quán dữ liệu, không phải độ chính xác của mô hình AI.

Nhóm thiếu hóa đơn tại Baton Rouge được đề xuất đánh dấu `INCOMPLETE_GROUND_TRUTH` và tạm loại khỏi dữ liệu huấn luyện có giám sát.

Do `payment_id` có thể trùng giữa hai khu vực và `invoice_id` có thể trùng giữa các nhà cung cấp, khóa định danh dự kiến được xây dựng như sau:

- Payment: `source + region + payment_id`.
- Invoice: `source + region + vendor + invoice_id`.

ID gốc vẫn được giữ lại để truy vết.

### 3.3. Chương trình khảo sát

Sử dụng `scripts/inspect_datasets.py` và `scripts/validate_labels.py` với tham số `--data-root`. Xem README để tái lập.

## 4. Schema dữ liệu và ánh xạ ERP.Core

### 4.1. Ánh xạ dữ liệu

Hai nguồn dữ liệu sẽ được chuẩn hóa về cùng một schema logic để phục vụ bài toán ranking.

| Trường chuẩn hóa | BenchRec | MoteML |
|---|---|---|
| source_record_id | A_id/B_id | payment_id/invoice_id |
| transaction_date | valueDate | date |
| amount | amount | amount |
| currency | currencyCode | Chưa có trường riêng |
| description | transactionReferences | payee trong payments_bank |
| counterparty | Cần xác minh | vendor/payee |
| ledger_id | ID phía bút toán | invoice_id |
| ledger_date | valueDate | invoice_date |
| original_amount | amount | amount |
| open_amount | Cần xác minh | Cần tái dựng |
| prior_allocated_amount | Cần xác minh | Cần tái dựng |
| ground_truth_group | matchId/targetAllocation | invoice_ids |

Ánh xạ dự kiến Side A là sổ cái, Side B là ngân hàng theo tài liệu nhà phát hành; cần xác nhận trên Cash v1.0. Hóa đơn trong MoteML được sử dụng như ứng viên nghiệp vụ, không mặc định là bút toán ERP.Core đã ghi sổ.

Hai dataset được chuẩn hóa riêng, không ghép giao dịch BenchRec với hóa đơn MoteML để tạo đáp án.

### 4.2. Schema đầu vào

Thông tin context và dòng sao kê:

| Trường | Kiểu dữ liệu | Ý nghĩa |
|---|---|---|
| context_id | string | ID ngữ cảnh đối soát |
| source | string | Nguồn dữ liệu |
| source_version | string | Phiên bản nguồn |
| schema_version | string | Phiên bản schema |
| input_snapshot | string | Snapshot đầu vào |
| cutoff | datetime | Thời điểm chốt |
| statement_id | string | ID dòng sao kê |
| transaction_date | date | Ngày giao dịch |
| currency | string | Mã tiền tệ |
| amount | decimal | Số tiền có dấu |
| description | string | Diễn giải |

Thông tin bút toán ứng viên:

| Trường | Kiểu dữ liệu | Ý nghĩa |
|---|---|---|
| ledger_id | string | ID bút toán |
| ledger_date | date | Ngày bút toán |
| currency | string | Mã tiền tệ |
| original_amount | decimal | Số tiền ban đầu |
| open_amount | decimal | Số tiền còn mở |
| prior_allocated_amount | decimal | Số tiền đã phân bổ |
| counterparty | string/null | Đối tác |
| description | string/null | Diễn giải |
| source_version | string | Phiên bản bản ghi |

Thông tin nhóm ứng viên:

| Trường | Kiểu dữ liệu |
|---|---|
| candidate_group_id | string |
| context_id | string |
| ledger_ids | array[string] |
| allocation_amounts | array[decimal] |
| amount_difference | decimal |
| date_difference_days | number |
| text_similarity | number |
| currency_match | boolean/null |
| candidate_type | string |

`candidate_type` gồm `ONE_TO_ONE` và `ONE_TO_MANY`.

Các trường còn thiếu như tiền tệ, số dư mở hoặc thông tin phân bổ không được tự điền khi chưa có căn cứ. Trường hợp thiếu dữ liệu bắt buộc cần được đánh dấu unknown hoặc từ chối đề xuất.

### 4.3. Schema đầu ra

| Trường | Ý nghĩa |
|---|---|
| prediction_id | ID kết quả dự đoán |
| context_id | ID ngữ cảnh |
| input_snapshot | Snapshot đầu vào |
| cutoff | Thời điểm chốt |
| model_version | Phiên bản mô hình |
| source_version | Phiên bản nguồn |
| schema_version | Phiên bản schema |
| status | proposed/abstained/failed |
| candidates | Tối đa ba nhóm ứng viên |
| confidence | Mức chắc chắn nếu đã hiệu chuẩn |
| uncertainty | Thông tin không chắc chắn |
| abstain_reason | Lý do từ chối đề xuất |

Mỗi nhóm ứng viên trong output chứa `candidate_group_id`, `ledger_ids`, `allocation_amounts`, `score`, chênh lệch số tiền, chênh lệch ngày và lý do đề xuất.

Điểm ranking không mặc định là xác suất đúng. Kết quả chỉ được áp dụng sau khi validator kiểm tra số dư, tiền tệ, quyền, phiên bản dữ liệu và có xác nhận của kế toán.

Schema trên là thiết kế logic dự kiến, cần thống nhất với thành viên phụ trách ACC-MF-04 trước khi tích hợp.

## 5. Ground truth, cutoff và chất lượng dữ liệu

### 5.1. Quy tắc gán nhãn

Ground truth được xây dựng dựa trên các nhóm đối soát có đáp án từ nguồn dữ liệu và được xác minh lại trước khi sử dụng.

| Nhãn | Ý nghĩa |
|---|---|
| Positive | Nhóm ứng viên đúng đã xác minh |
| Negative | Nhóm ứng viên sai đã xác minh |
| Hard negative | Nhóm sai nhưng gần giống nhóm đúng |
| Unknown | Chưa đủ căn cứ xác định đúng hoặc sai |
| No-match | Đã xác nhận không có nhóm đúng trong phạm vi đối soát |

Không sử dụng kết quả dự đoán của mô hình làm ground truth độc lập. Các trường hợp thiếu nhãn hoặc thiếu hóa đơn không được tự động chuyển thành negative hoặc no-match.

Hướng dẫn gán nhãn, quy trình review và xử lý bất đồng sẽ được trình bày trong tài liệu labeling guidelines.

### 5.2. Cutoff và chống data leakage

Cutoff là thời điểm hệ thống chốt dữ liệu để thực hiện đối soát. Trong bước khảo sát MoteML, nhóm tạm sử dụng ngày sao kê để kiểm tra ngày hóa đơn.

Khi xây dựng dataset chính thức, chỉ sử dụng các bút toán đã tồn tại và thông tin phân bổ có trước cutoff. Hóa đơn có ngày trước cutoff vẫn cần kiểm tra trạng thái còn mở, tránh sử dụng lại hóa đơn đã thanh toán.

Các nguyên tắc chính:

- Không đưa matchId, targetAllocation hoặc invoice_ids của đáp án vào feature.
- Không sử dụng thông tin phát sinh sau cutoff hoặc thông tin không có tại thời điểm suy luận.
- Không chia cùng giao dịch, nhóm đối soát hoặc thực thể liên quan sang nhiều tập dữ liệu.

BenchRec Eval/Solution đã được sử dụng để khảo sát tính toàn vẹn dữ liệu. Việc lựa chọn tập test cuối độc lập cần được xác định trước khi huấn luyện.

Quy tắc cutoff, horizon xác nhận nhãn và cửa sổ quan sát vẫn đang chờ thống nhất tại G0.

## 6. Ngữ nghĩa dữ liệu và tham chiếu

### 6.1. Nguồn BenchRec

- Đơn vị phát hành: Operartis.
- Phiên bản khảo sát: Cash v1.0.
- Công bố tại ACM ICAIF 2023.
- Nguồn gốc: dữ liệu đối soát thực tế giữa sổ cái và ngân hàng, đã được làm xáo trộn để bảo mật thông tin.
- Vai trò trong đồ án: nguồn dữ liệu chính.

Nguồn tham khảo:

https://www.operartis.com/post/evaluating-machine-learning-matching-solutions-metrics-over-marketing

https://www.kaggle.com/datasets/benchmarkteam/benchrec-real-world-cash-reconciliation-dataset

Theo ghi nhận nguồn của thành viên 4, Kaggle công bố CC BY 4.0. Cần lưu bằng chứng giấy phép tương ứng phiên bản tải và xác nhận phạm vi sử dụng trước G0.

Không đánh dấu license_verified là true khi chưa đủ bằng chứng.

### 6.2. Xác minh cấu trúc BenchRec

Tài liệu cấu trúc dữ liệu của Operartis:

https://www.operartis.com/reconciliation-data-schema-template

| Trường dữ liệu | Ý nghĩa nghiệp vụ |
|---|---|
| A_transactionType | Giao dịch nội bộ |
| B_transactionType | Giao dịch bên ngoài |
| A_id | Định danh giao dịch nội bộ |
| B_id | Định danh giao dịch bên ngoài |
| A_allocation | Đặc điểm nghiệp vụ xác định tính tương đương |
| targetAllocation | Allocation đích cần đối soát |
| matchId | Định danh liên kết đối soát |
| matchDate | Ngày thực hiện đối soát |
| matchRule | Quy tắc đối soát lịch sử |
| matchedBy | Người hoặc hệ thống thực hiện đối soát |
| A_importDate | Ngày nhập giao dịch nội bộ |
| B_importDate | Ngày nhập giao dịch bên ngoài |
| A_valueDate | Ngày giá trị của giao dịch nội bộ |
| B_valueDate | Ngày giá trị của giao dịch bên ngoài |

Đối với nghiệp vụ đối soát sổ cái và ngân hàng, Side A được ánh xạ dự kiến sang giao dịch sổ cái và Side B sang giao dịch ngân hàng.

Ánh xạ này có căn cứ từ tài liệu của nhà phát hành, nhưng vẫn cần đối chiếu với phiên bản Cash v1.0 và dữ liệu thực tế trước khi sử dụng chính thức.

### 6.3. Ngữ nghĩa allocation

Các giao dịch Side A có cùng allocation có thể tương đương về mặt nghiệp vụ.

Target chứa nhiều allocation được biểu diễn dưới dạng danh sách phân cách bằng dấu phẩy và nằm trong dấu ngoặc.

Kết quả khảo sát trước đó:

| Trạng thái | Số lượng |
|---|---:|
| EXACT_UNIQUE_REFERENCE | 37678 |
| AMBIGUOUS_REFERENCE | 23384 |
| POSSIBLE_GROUP_REFERENCE | 6678 |
| UNKNOWN_TARGET | 1235 |

Không tự động chọn một ledger ID khi nhiều giao dịch có cùng allocation.

Cần kiểm tra thành viên nhóm, số tiền, thời điểm dữ liệu có hiệu lực và tính đầy đủ của tham chiếu trước khi xác lập nhãn.

### 6.4. Nguồn MoteML

Nguồn phát hành:

https://huggingface.co/datasets/moteml/match-payment-bench

- Vai trò: nguồn dữ liệu bổ sung.
- Giấy phép khai báo: public-domain-and-cc-by.
- Dữ liệu thanh toán có nguồn gốc từ các cơ quan chính quyền địa phương tại Mỹ.
- Dòng sao kê và tập hóa đơn mở được tái dựng.
- Phiên bản giấy phép CC BY cụ thể chưa được xác minh.
- Không mặc định currency hoặc open_amount khi chưa đủ bằng chứng.

Nguồn dữ liệu Baton Rouge:

https://data.brla.gov/d/7qhq-wwsg

Nguồn dữ liệu Urbana:

https://illinois-edp.data.socrata.com/d/p34w-i7rn

## 7. Kết quả chuẩn bị dữ liệu tuần 1

### 7.1. Phân tích cấu trúc tham chiếu BenchRec

BenchRec được sử dụng làm nguồn khảo sát chính
cho bài toán xếp hạng ứng viên đối soát ngân hàng.

Kết quả phân tích tập Train:

| Chỉ tiêu | Số lượng |
|---|---:|
| Giao dịch phía A | 80.879 |
| Giao dịch phía B | 68.975 |
| Allocation phân biệt phía A | 54.810 |
| Target đơn | 61.062 |
| Target dạng nhóm | 6.678 |
| Target chưa xác định | 1.235 |
| Tham chiếu phân giải duy nhất toàn cục | 41.320 |
| Tham chiếu allocation còn mơ hồ | 26.420 |
| Tham chiếu phân giải theo nhóm lịch sử | 51.897 |

Target dạng danh sách được phân tích thành các thành viên
allocation riêng biệt. Không sử dụng toàn bộ chuỗi target
làm một định danh ledger duy nhất.

Việc phân giải tham chiếu theo nhóm lịch sử chỉ phục vụ
kiểm tra ground truth, không được đưa các trường kết quả
đối soát lịch sử vào đặc trưng đầu vào khi sinh candidate.

### 7.2. Kiểm tra quy tắc nghiệp vụ sơ bộ

Quy tắc dấu số tiền ban đầu được kiểm tra và phát hiện
không phù hợp với phần lớn tham chiếu BenchRec.

Sau khi khảo sát, quy tắc chênh lệch số tiền được điều chỉnh
theo giả thuyết thực nghiệm:

amount_difference = abs(bank_amount - ledger_total)

Đây là giả thuyết phù hợp hơn với dữ liệu quan sát,
chưa phải quy tắc nghiệp vụ đã được phê duyệt.

| Kết quả kiểm tra V2 | Số lượng |
|---|---:|
| Tham chiếu được kiểm tra | 51.897 |
| Vượt qua kiểm tra sơ bộ | 44.941 |
| Cần xem xét thêm | 6.956 |
| One-to-one vượt kiểm tra sơ bộ | 44.889 |
| One-to-many vượt kiểm tra sơ bộ | 52 |

Số dư mở, lịch sử phân bổ và cutoff nghiệp vụ vẫn
chưa được xác minh đầy đủ.

### 7.3. Chuẩn bị Context

Từ các tham chiếu vượt kiểm tra sơ bộ, chọn 1.000 context
để khảo sát khả năng sinh và xếp hạng ứng viên.

| Loại tham chiếu | Số context |
|---|---:|
| One-to-one | 948 |
| One-to-many | 52 |
| Tổng | 1.000 |

Random seed: 42.

Mẫu khảo sát được lựa chọn có điều kiện theo tham chiếu
lịch sử, bao gồm toàn bộ 52 trường hợp one-to-many
vượt kiểm tra sơ bộ.

Do đó, mẫu không đại diện cho phân bố giao dịch thực tế
và không được sử dụng làm tập kiểm thử độc lập cuối cùng.

### 7.4. Candidate Generation

Hai phiên bản sinh ứng viên được xây dựng để kiểm tra
tính khả thi của cấu trúc candidate group.

| Tham số | Giá trị |
|---|---|
| Khoảng thời gian tìm kiếm | 30 ngày |
| Candidate đơn tối đa | 20 |
| Candidate nhóm tối đa | 10 |
| Ledger tối đa trong một nhóm | 3 |
| Kích thước pool tạo nhóm | 20 |
| Kiểm tra tiền tệ | Có |
| Kiểm tra ngày và thời điểm import | Có |
| Số dư mở | Chưa xác minh |

V1 giới hạn thành viên nhóm theo dấu và độ lớn số tiền.

V2 cho phép thành viên khác dấu và thành viên có số tiền
lớn hơn giao dịch ngân hàng nhằm khảo sát các nhóm
có bù trừ số tiền.

Cả hai phiên bản không đọc file tham chiếu lịch sử
trong quá trình sinh candidate.

| Chỉ tiêu | V1 | V2 |
|---|---:|---:|
| Context | 1.000 | 1.000 |
| Candidate Objects | 29.990 | 30.000 |
| Candidate đơn | 20.000 | 20.000 |
| Candidate nhóm | 9.990 | 10.000 |
| Candidate khớp số tiền | 1.481 | 1.504 |
| Context có tham chiếu trong pool | 948 | 949 |
| Reference Coverage | 94,8% | 94,9% |
| One-to-one Coverage | 948/948 | 948/948 |
| One-to-many Coverage | 0/52 | 1/52 |

Kết quả V2 được giữ làm bằng chứng khảo sát mới nhất.
V1 được giữ để phục vụ đối chiếu và truy vết.

Coverage chỉ đo khả năng tìm thấy tham chiếu lịch sử
trong candidate pool, không phải độ chính xác mô hình.

Khả năng sinh nhóm one-to-many còn hạn chế.
Có 51/52 tham chiếu nhóm chưa xuất hiện trong pool V2.

### 7.5. Phân bố trạng thái nhãn dự thảo

| Trạng thái | Số candidate |
|---|---:|
| HISTORICAL_POSITIVE_CANDIDATE | 949 |
| NEGATIVE_REVIEW_CANDIDATE | 25.117 |
| HARD_NEGATIVE_REVIEW_CANDIDATE | 2.033 |
| UNKNOWN_REFERENCE_NOT_IN_POOL | 1.530 |
| UNKNOWN_PARTIAL_REFERENCE | 371 |
| Tổng | 30.000 |

Tỷ lệ hard negative cần xem xét trên tổng số negative
cần xem xét là khoảng 7,49%.

Đây không phải tỷ lệ hard negative đã xác minh.

| Nhãn chính thức | Số lượng |
|---|---:|
| Positive | 0 |
| Negative | 0 |
| Hard Negative | 0 |
| Tổng nhãn đã xác minh | 0 |

Không chuyển tự động trạng thái tham chiếu lịch sử
thành nhãn nghiệp vụ đã xác minh.

### 7.6. Vai trò bổ sung của MoteML

| Chỉ tiêu | Số lượng |
|---|---:|
| Payment Context | 2.486 |
| Ledger Invoice Rows | 5.720 |
| Tham chiếu đầy đủ | 2.485 |
| Tham chiếu không đầy đủ | 1 |
| Tham chiếu nhiều hóa đơn | 642 |
| Nhóm lớn hơn ba hóa đơn | 261 |
| Nhóm cùng số tiền có nhiều vendor | 235 |

MoteML cung cấp thêm bằng chứng cấu trúc cho bài toán
đối soát nhiều hóa đơn và phân biệt các đối tượng
có số tiền giống nhau.

Bank description và ngày giao dịch ngân hàng được
tái dựng từ dữ liệu thanh toán nguồn.

Tiền tệ, số dư mở và no-match chưa được xác minh.

Một tham chiếu không đầy đủ được loại khỏi bản chia
dữ liệu dự thảo, không được gán thành no-match.

### 7.7. Kiểm tra các trường hợp khó

| Trường hợp | Bằng chứng khảo sát | Trạng thái |
|---|---|---|
| Phí ngân hàng | Chưa xác định | NOT_VERIFIED |
| Cùng tiền, khác đối tượng | 416 candidate BenchRec; 235 nhóm MoteML | REVIEW_REQUIRED |
| Gộp hóa đơn | 52 context BenchRec; 642 tham chiếu MoteML | PRELIMINARY |
| Sai tiền tệ | Chưa có bằng chứng phù hợp | NOT_VERIFIED |
| Thiếu ledger | 1 tham chiếu MoteML không đầy đủ | INCOMPLETE_REFERENCE |
| No-match | 1.235 target BenchRec chưa xác định | UNKNOWN_TARGET |
| Kết hợp điều kiện khó | 4.632 context có nhiều điều kiện kiểm tra | REVIEW_REQUIRED |

Không đồng nhất target thiếu với no-match.
Không đồng nhất tham chiếu thiếu với nghiệp vụ thiếu ledger.
Không tạo dữ liệu tổng hợp để thay thế bằng chứng xác minh.

### 7.8. Group Split và kiểm tra Data Leakage

BenchRec sử dụng nhóm liên kết context dựa trên:

- Historical Match Group ID.
- Reference Ledger ID.
- Candidate Ledger ID.

Thuật toán Union-Find xác định 547 nhóm liên kết
trong 1.000 context khảo sát.

Nhóm lớn nhất có 19 context.

Có 2.692 candidate ledger được nhiều context sử dụng.
Khi xét đồng thời reference và candidate ledger,
có 2.704 ledger được nhiều context sử dụng.

Bản chia dự thảo giữ nguyên toàn bộ nhóm liên kết.

| Split | Context | Candidate | Component |
|---|---:|---:|---:|
| Draft Train | 700 | 21.000 | 384 |
| Draft Validation | 150 | 4.500 | 81 |
| Draft Test | 150 | 4.500 | 82 |
| Tổng | 1.000 | 30.000 | 547 |

Random seed: 42.

BenchRec vượt qua 21 phép kiểm tra trùng ID
giữa ba cặp tập dữ liệu.

MoteML được chia sơ bộ theo tên đối tượng chuẩn hóa,
kết hợp kiểm tra context và reference ledger.

| Split | Context |
|---|---:|
| Draft Train | 1.739 |
| Draft Validation | 373 |
| Draft Test | 373 |
| Tổng | 2.485 |

MoteML vượt qua 9 phép kiểm tra trùng ID.

Tổng cộng 30 phép kiểm tra đã ghi nhận không phát hiện
ID trùng giữa các tập trong phạm vi kiểm tra.

Các hạn chế còn lại:

- Chưa xác minh entity mapping đầy đủ cho BenchRec.
- Chưa xác minh các tên khác nhau của cùng một đối tượng.
- Chưa hoàn tất kiểm tra văn bản trùng hoặc gần trùng.
- MoteML chưa có candidate pool để kiểm tra candidate ledger.
- Chưa có tập kiểm thử độc lập chính thức.

### 7.9. Đối chiếu chỉ tiêu dữ liệu

| Yêu cầu | Ngưỡng | Kết quả | Trạng thái |
|---|---:|---:|---|
| Context | >=500 | 1.000 | DRAFT_COUNT_MET |
| Candidate Objects | >=2.000 | 30.000 | DRAFT_COUNT_MET |
| Verified Labeled Pairs | >=5.000 | 0 | NOT_MET |
| Official Test Context | >=100 | 0 | NOT_MET |
| Verified Hard Negative | >=30% | Chưa xác định | NOT_MEASURABLE |
| Group Split | Bắt buộc | Hai nguồn | DRAFT_COMPLETED |
| Leakage Audit | Bắt buộc | 30 phép kiểm tra | PARTIAL_CHECKS_PASSED |
| Hard Cases | Bắt buộc | Có ma trận bằng chứng | NOT_VERIFIED |
| No-match | Bắt buộc | 0 xác minh | NOT_VERIFIED |
| Source Rights | Bắt buộc | Đang xác minh | NOT_VERIFIED |

Dữ liệu tổng hợp nếu được phê duyệt chỉ bổ sung train, stress test và fixture theo DATA-01; không dùng test toàn dữ liệu tự sinh để tuyên bố đạt yêu cầu.

## 8. Manifest tuần 1 — minh chứng lịch sử

Snapshot tuần 1 sử dụng manifest v0.2 với 81/81 checksum hợp lệ. Manifest hiện hành đã được nâng lên v0.5 (xem mục 12). Dữ liệu xử lý lưu ngoài repository. Quyền sử dụng hai nguồn chưa được xác minh đầy đủ; G0 PENDING, G1 NOT_COMPLETED. Không bắt đầu huấn luyện chính thức khi chưa đủ điều kiện.


## 9. Cập nhật chuẩn bị dữ liệu tuần 2

Các kết quả ở mục 3 và 7 là minh chứng tuần 1, không phải trạng thái mới nhất của MoteML. Tuần 2 mở rộng khảo sát nguồn bổ sung này, không thay đổi raw data hoặc candidate pool BenchRec V2.

### 9.1. Kiểm tra tham chiếu lịch sử

| Chỉ tiêu | Baton Rouge | Urbana | Tổng |
|---|---:|---:|---:|
| Context | 2.116 | 370 | 2.486 |
| Tham chiếu phân giải được | 2.116 | 370 | 2.486 |
| Nhóm khớp tổng tiền | 2.116 | 370 | 2.486 |
| Nhóm cần chuẩn hóa tên | 1 | 0 | 1 |
| Nhóm chưa phân giải | 0 | 0 | 0 |

Chuẩn hóa tên bằng cách chuyển chữ hoa, bỏ khoảng trắng đầu/cuối, gộp khoảng trắng liên tiếp và chuẩn hóa khoảng trắng quanh ký tự `&`. Không loại bỏ hậu tố pháp nhân. Không phát hiện trùng khóa sau chuẩn hóa trong phạm vi kiểm tra.

Một tham chiếu thiếu ở tuần 1 được phân giải ở bước audit tuần 2. Không sửa answer key hoặc ghi đè dữ liệu transformed tuần 1. Kết quả khớp tiền là kiểm tra tính nhất quán lịch sử, không phải nhãn đã xác minh độc lập.

Minh chứng: `MoteML/reports/payment_history_audit.json`.

### 9.2. Schema khảo sát MoteML

Schema logic ở mục 4 là thiết kế dự kiến; các file CSV khảo sát chưa phải payload API chính thức.

| File | Trường chính và ý nghĩa |
|---|---|
| `bank_transactions.csv` | `source`, `region`, `context_id`, `transaction_id`, `transaction_date`, `amount`, `description`, `currency`, `currency_status`, `data_origin` |
| `ledger_invoices.csv` | `source`, `region`, `ledger_id`, `invoice_id`, `invoice_date`, `recorded_amount`, `vendor`, `currency`, `open_amount`, `balance_status` |
| `matching_references.csv` | `source`, `region`, `context_id`, `reference_vendor`, `reference_invoice_ids`, `reference_ledger_ids`, `reference_status` |
| `draft_contexts.csv` | Định danh context, dữ liệu sao kê tái dựng, cutoff tạm thời và trạng thái dữ liệu chưa xác minh |
| `draft_candidate_pool.csv` | `context_id`, `candidate_id`, `candidate_type`, `ledger_ids` (JSON array), `heuristic_rank`, `amount_difference`, `relative_amount_difference`, `date_difference_days` và thông tin ứng viên |
| `draft_candidate_label_audit.csv` | `source`, `region`, `context_id`, `candidate_id`, `candidate_type`, `draft_reference_label`, `draft_label_status`, `historical_reference_overlap`, `hard_negative_candidate`, `review_status`, `relevance_label`, `is_hard_negative` |

Các trường `relevance_label` và `is_hard_negative` chưa được điền nhãn chính thức. Khóa nguồn và khu vực được giữ để truy vết. Tiền tệ và số dư mở chưa xác minh; không tự gán USD hoặc VND. Cutoff khảo sát là ngày sao kê tái dựng, không chứng minh thời điểm dữ liệu có sẵn trong ERP.

### 9.3. Candidate pool và độ phủ

| Tham số | Giá trị |
|---|---:|
| Date window | 90 ngày |
| Single candidates tối đa | 20 |
| Group search pool | 12 |
| Group candidates tối đa | 10 |
| Kích thước nhóm | 2–5 |

Candidate generation không đọc đáp án lịch sử. Trong 5.720 dòng hóa đơn, 32 dòng có recorded amount âm không được đưa vào pool positive-only hiện tại. Không xóa dữ liệu gốc hoặc mặc định các dòng âm là lỗi. Có 18 context tham chiếu chứa hóa đơn âm, đều chưa tìm được nhóm tham chiếu trong pool.

| Chỉ tiêu | Kết quả |
|---|---:|
| Context có candidate | 2.486 |
| Candidate objects | 73.612 |
| One-to-one candidates | 49.720 |
| One-to-many candidates | 23.892 |
| Candidate khớp số tiền | 5.755 |
| Candidate ID trùng | 0 |
| Context tìm thấy tham chiếu | 2.103 |
| Context chưa tìm thấy tham chiếu | 383 |
| Reference coverage | 84,59% |
| One-to-one coverage | 1.774/1.844 (96,20%) |
| One-to-many coverage | 329/642 (51,25%) |
| Reference Hit@3 | 82,50% |
| Reference Hit@5 | 83,79% |
| Exploratory reference MRR | 0,8038 |

Nguyên nhân thiếu tham chiếu gồm giới hạn kích thước nhóm (156), lọc số tiền không dương (18), cửa sổ ngày (146), giới hạn pool hoặc tìm kiếm (102). Một context có thể có nhiều nguyên nhân, nên không cộng các số này thành số context thiếu.

Các chỉ số chỉ đánh giá pool và thứ tự heuristic khảo sát, không phải kết quả mô hình hoặc official test. Không điều chỉnh pool dựa trên đáp án để làm đẹp coverage.

### 9.4. Nhãn dự thảo và hard cases

| Trạng thái | Candidate |
|---|---:|
| HISTORICAL_POSITIVE_CANDIDATE | 2.103 |
| NEGATIVE_REVIEW_CANDIDATE | 53.286 |
| HARD_NEGATIVE_REVIEW_CANDIDATE | 4.364 |
| UNKNOWN_REFERENCE_NOT_IN_POOL | 11.423 |
| UNKNOWN_PARTIAL_REFERENCE | 2.436 |
| Tổng | 73.612 |

Hard negative review gồm 3.312 candidate khớp tiền chính xác và 1.052 candidate gần tiền, thuộc 1.028 context. Quy tắc khảo sát: khớp tiền chính xác hoặc chênh lệch tương đối không quá 1% và chênh lệch ngày không quá 3 ngày. Tỷ lệ dự thảo là 4.364/57.650 = 7,5698%. Chưa có nhãn âm xác minh để đo tỷ lệ chính thức; chưa resampling.

Tám fixture nghiệp vụ đã được chuẩn bị: thanh toán một phần, gộp hóa đơn, phí ngân hàng, cutoff, cùng tiền khác đối tượng, sai tiền tệ, không có ledger và kết hợp nhóm + phí + cutoff. Đây là tình huống minh họa chưa thực thi, không phải official test.

### 9.5. Ánh xạ nghiệp vụ ACC-MF-04 (dự thảo trao đổi TV3)

| Nghiệp vụ | Yêu cầu dữ liệu và ví dụ |
|---|---|
| Thanh toán một phần | Hóa đơn 10 triệu đã phân bổ 6 triệu, số còn mở tại cutoff là 4 triệu. AI cần số còn mở, không dùng số tiền ban đầu thay thế. |
| Gộp hóa đơn | Dòng ngân hàng 5 triệu có thể tương ứng hai khoản 2 triệu và 3 triệu; không phân bổ trùng. |
| Phí ngân hàng | Ví dụ hóa đơn 5 triệu và phí 11 nghìn, dòng ngân hàng 5,011 triệu. Phí tách khỏi allocation; chính sách xử lý và dấu tiền chờ G0. |
| Cutoff | Chỉ dùng dữ liệu và phân bổ đã có hiệu lực tại thời điểm chốt; ngày giao dịch đơn thuần không đủ. |

Các số tiền VND trên là fixture minh họa, không phải tiền tệ đã xác minh của MoteML. TV3 dự kiến sử dụng `acc_open_items`, `acc_payment_allocations`, `acc_bank_statements`, `acc_bank_statement_lines` và `acc_reconciliations`. Tên cột số dư, ID ledger trả về, cách lưu nhóm, phí và snapshot còn chờ thống nhất với TV2, TV3 và Leader.

Hợp đồng tích hợp dự thảo dùng decimal string cho số tiền, `input_snapshot`, `cutoff`, `source_version`, `schema_version`, `model_version`; tối đa ba nhóm xếp theo score. Trạng thái phản hồi dự kiến `success/no_match/insufficient_data/error` và cờ `abstained`, khác với trạng thái vòng đời prediction ở mục 4.3. Confidence không đồng nhất với score. Chưa chốt API hoặc tích hợp hệ thống.

AI chỉ đề xuất; validator ACC-MF-04 kiểm tra độc lập và kế toán xác nhận trước khi ghi nhận kết quả.

### 9.6. Strict group split và leakage

Kiểm tra liên kết qua context, tên đối tượng chuẩn hóa, reference ledger và candidate ledger cho toàn bộ pool MoteML. Seed 42, tỷ lệ mục tiêu 70/15/15.

| Hạng mục | Kết quả |
|---|---:|
| Connected components | 1 |
| Context trong nhóm lớn nhất | 2.486 (100%) |
| Draft train | 2.486 |
| Draft validation | 0 |
| Draft test | 0 |
| Phép kiểm tra overlap | 21 |
| ID overlap phát hiện | 0 |

Zero overlap khi hai tập rỗng không chứng minh tính độc lập. Kết quả là BLOCKED, không phải split hợp lệ. Không dùng tập draft train này để huấn luyện. Cần kiểm tra nguyên nhân liên kết, entity aliases, duplicate/paraphrase và xem xét phân vùng nguồn trước khi sinh candidate riêng từng tập theo giao thức được phê duyệt. Không xóa tùy ý candidate hoặc chia ngẫu nhiên để đạt tỷ lệ.

Minh chứng: `MoteML/splits/week2_strict/split_metadata.json` và `leakage_report.csv` cùng thư mục.

## 10. Manifest v0.3 — minh chứng tuần 2 ban đầu

Manifest v0.3 trước khi mở rộng G1 ghi nhận 99 file (43 BenchRec, 46 MoteML, 10 assessment reports). Kiểm tra độc lập bằng `--verify-only`: 99/99 PASS, không có lỗi checksum. Snapshot tuần 2 bổ sung 18 file minh chứng so với tuần 1. Bốn biểu đồ tuần 2 được tạo thành công sau khi đối chiếu ba checksum đầu vào.

| Yêu cầu | Kết quả tuần 2 | Trạng thái |
|---|---|---|
| >=500 independent contexts | 2.486 context khảo sát | DRAFT_COUNT_MET |
| >=2.000 candidate objects | 73.612 | DRAFT_COUNT_MET |
| >=5.000 verified labeled pairs | 0 | NOT_MET |
| >=100 official test contexts | 0 | NOT_MET |
| >=30% verified hard negatives | Chưa đo được | NOT_MEASURABLE |
| Group split | Một component | BLOCKED |
| Leakage | Chưa có split độc lập | NOT_ESTABLISHED |
| Hard cases | 8 fixture chưa thực thi | NOT_VERIFIED |
| Verified no-match | 0 | NOT_VERIFIED |
| Source usage rights | Chờ xác nhận đầy đủ | NOT_VERIFIED |
| Manifest và SHA256 | 99/99 | VERIFIED |

Minh chứng: `assessment_reports/week2_dataset_requirement_matrix.csv`, `week2_dataset_requirement_summary.json` và `week2_hard_case_summary.json` cùng thư mục. Các file minh chứng dữ liệu nằm ngoài repository; manifest lưu thông tin truy vết và checksum.

G0 PENDING, G1 NOT_COMPLETED. Chưa xác minh đầy đủ quyền sử dụng, horizon, cutoff, số dư mở, nhãn và tính độc lập của tập test. Chưa huấn luyện, chưa chạy baseline chính thức, chưa tích hợp ACC-MF-04. Xem [README](README.md) để tái lập và [báo cáo tuần 2](reports/TV4_week2_report.md) để theo dõi tiến độ.


## 11. Mở rộng chuẩn bị G1 — source-first partition (v0.4)

Các kết quả mục 9–10 được giữ làm minh chứng lịch sử. Mục này ghi nhận snapshot v0.4, chưa phải dataset được nghiệm thu.

### 11.1. Phân vùng nguồn trước khi sinh candidate

Strict split sau khi sinh candidate tạo một connected component chứa toàn bộ 2.486 context. Phương án mới phân vùng context và ledger trước, sau đó sinh candidate riêng trong từng tập và từng khu vực. Liên kết tham chiếu lịch sử chỉ dùng để giữ các bản ghi liên quan cùng tập, không làm feature hoặc đầu vào sinh candidate.

Seed 42, tỷ lệ mục tiêu 70/15/15. Nhóm thực thể được xây dựng bằng Union-Find. Quy tắc alias bảo thủ chuẩn hóa dấu câu và hậu tố pháp nhân để gom nhóm chống leakage; không thay đổi khóa tra cứu hóa đơn hoặc khẳng định hai tên là cùng pháp nhân. Sau xử lý alias, số component giảm từ 1.120 xuống 1.112; nhóm lớn nhất có 41 context.

| Tập dự thảo | Context | Ledger nguồn | Component | Candidate |
|---|---:|---:|---:|---:|
| Train | 1.740 | 3.456 | 780 | 51.444 |
| Validation | 373 | 1.459 | 166 | 11.098 |
| Test | 373 | 805 | 166 | 10.973 |
| Tổng | 2.486 | 5.720 | 1.112 | 73.515 |

Tỷ lệ context lần lượt 69,992%, 15,004%, 15,004%. Cả ba tập đều không rỗng. Đây là phân vùng khảo sát khả thi, chưa phải official split; toàn bộ nguồn MoteML đã được khảo sát trước đó.

### 11.2. Schema minh chứng phân vùng

Thư mục gốc: `MoteML/splits/week2_source_partition/` ngoài repository.

| File | Trường chính hoặc vai trò |
|---|---|
| `context_assignments.csv` | `context_id`, `region`, `entity_group`, `split` |
| `ledger_assignments.csv` | `ledger_id`, `region`, `entity_group`, `split` |
| `split_summary.csv` | Thống kê context, ledger và component theo tập |
| `leakage_report.csv` | Kết quả kiểm tra overlap giữa các tập |
| `split_metadata.json` | Seed, chính sách nhóm, kết quả phân vùng và checksum |
| `candidates/draft_candidate_pool.csv` | Schema candidate ở mục 9.2, bổ sung `split`; `ledger_ids` là JSON array |
| `candidates/candidate_context_statistics.csv` | Thống kê ứng viên theo context |
| `candidates/candidate_leakage_report.csv` | Kiểm tra candidate ledger giữa các tập |
| `candidates/candidate_generation_summary.json` | Cấu hình, số lượng và checksum |
| `candidates/draft_candidate_label_audit.csv` | Schema audit ở mục 9.2, bổ sung `split` |
| `candidates/candidate_reference_coverage.csv` | Kết quả tìm thấy tham chiếu, rank và nguyên nhân thiếu theo context |
| `candidates/candidate_coverage_summary.json` | Coverage và phân bố nhãn dự thảo |
| `review_preparation/train_review_queue.csv` | Danh sách cặp train chờ kiểm duyệt |
| `review_preparation/train_selection_key.csv` | Khóa truy vết lựa chọn mẫu review; giữ riêng với dữ liệu review độc lập |
| `review_preparation/review_preparation_summary.json` | Seed, phân bố mẫu và checksum |
| `extended_leakage_audit/entity_alias_review.csv` | Cờ tên thực thể tương tự giữa các tập |
| `extended_leakage_audit/transaction_duplicate_review.csv` | Cờ giao dịch trùng hoặc gần trùng trong phạm vi screening |
| `extended_leakage_audit/extended_leakage_summary.json` | Phạm vi, ngưỡng, kết quả screening và checksum |

Bảng mô tả trường chính và vai trò, không phải đặc tả đầy đủ mọi cột CSV. Không dùng metadata tham chiếu, khóa chọn mẫu hoặc split làm feature ranking. Schema API dự kiến tại mục 4 và 9.5 không thay đổi.

### 11.3. Candidate pool sau phân vùng

Giữ cấu hình 90 ngày, tối đa 20 single, group pool 12, tối đa 10 group, kích thước nhóm 2–5. Không đọc answer key khi sinh candidate; chỉ sử dụng ledger cùng region và split. Recorded amount vẫn chưa phải open balance. 32 dòng hóa đơn âm không được đưa vào pool; không sửa raw data.

| Chỉ tiêu | Kết quả |
|---|---:|
| Context có candidate | 2.486 |
| Candidate objects | 73.515 |
| Single candidates | 49.720 |
| Group candidates | 23.795 |
| Candidate khớp tiền | 4.556 |
| Context tìm thấy tham chiếu | 2.113 |
| Context thiếu tham chiếu | 373 |
| Reference coverage | 84,9960% |
| One-to-one coverage | 1.774/1.844 (96,20%) |
| One-to-many coverage | 339/642 (52,80%) |
| Reference Hit@3 | 82,90% |
| Reference Hit@5 | 84,19% |
| Exploratory reference MRR | 0,8076 |

Các chỉ số là kết quả khảo sát heuristic, không phải metric mô hình hoặc official test. Nguyên nhân thiếu tham chiếu: giới hạn nhóm 156, số tiền không dương 18, cửa sổ ngày 146, giới hạn pool/tìm kiếm 92; các nguyên nhân có thể chồng lấp.

### 11.4. Nhãn dự thảo và chuẩn bị review

| Trạng thái | Toàn pool | Queue train |
|---|---:|---:|
| HISTORICAL_POSITIVE_CANDIDATE | 2.113 | 1.462 |
| NEGATIVE_REVIEW_CANDIDATE | 55.026 | 2.038 |
| HARD_NEGATIVE_REVIEW_CANDIDATE | 2.644 | 1.500 |
| UNKNOWN_REFERENCE_NOT_IN_POOL | 11.108 | 0 |
| UNKNOWN_PARTIAL_REFERENCE | 2.624 | 0 |
| Tổng | 73.515 | 5.000 |

Tỷ lệ hard negative dự thảo toàn pool là 2.644/57.670 = 4,5847%. Queue train chọn 5.000 cặp thuộc 1.470 context, seed 42; tỷ lệ hard negative đề xuất trong các mẫu âm chờ review là 1.500/3.538 = 42,3968%. Không resampling validation/test. Queue không đại diện phân bố tự nhiên và không thay thế nhãn đã xác minh. Verified labels = 0; tỷ lệ hard negative chính thức chưa đo được. Cần review độc lập, ghi nhận bất đồng và adjudication theo DATA-02; không tự động điền nhãn từ selection key.

### 11.5. Leakage và giới hạn độc lập

12 phép kiểm tra overlap nguồn và 3 phép kiểm tra candidate ledger không phát hiện ID overlap giữa các tập. Extended screening giảm cờ alias từ 4 xuống 1 sau khi gom nhóm bảo thủ; cờ còn lại là hai tên xây dựng tương tự (similarity 0,9302), chưa xác minh cùng hay khác thực thể. Giữ nguyên cờ để review, không loại bỏ bản ghi nhằm làm đẹp kết quả.

Screening giao dịch không phát hiện cờ exact hoặc near duplicate với phạm vi số tiền bằng nhau, cửa sổ 3 ngày và ngưỡng tương tự 0,90. Đây không phải kiểm tra paraphrase ngữ nghĩa đầy đủ. Không tuyên bố hoàn toàn không leakage. 373 context test chỉ là exploratory test; official test contexts = 0.

### 11.6. Manifest v0.4 và đối chiếu G1

Manifest v0.4 (minh chứng lịch sử) bổ sung 18 file phân vùng/candidate/review/leakage và 2 file audit G1 vào 99 file trước đó. Kết quả verify-only: 119/119 PASS, failures rỗng (43 BenchRec, 64 MoteML, 12 assessment reports). Bản lưu trước xử lý alias được giữ riêng, không thuộc inventory hiện hành.

| Yêu cầu | Kết quả | Trạng thái |
|---|---|---|
| >=500 independent contexts | 2.486 khảo sát | DRAFT_COUNT_MET |
| >=2.000 candidate objects | 73.515 | DRAFT_COUNT_MET |
| >=5.000 verified labeled pairs | 0; 5.000 chờ review | NOT_MET |
| >=100 official test contexts | 0; 373 exploratory | NOT_MET |
| >=30% verified hard negatives | Chưa đo được | NOT_MEASURABLE |
| Group split | 1.112 component, ba tập không rỗng | DRAFT_FEASIBLE |
| Leakage audit | 15 kiểm tra ID, 1 cờ alias chưa xử lý | PARTIAL_CHECKS_PASSED |
| Hard cases | 8 fixture chưa thực thi | NOT_VERIFIED |
| Verified no-match | 0 | NOT_VERIFIED |
| Source usage rights | Pending | NOT_VERIFIED |
| Manifest và SHA256 | 119/119 | VERIFIED |

Audit `assessment_reports/g1_dataset_requirement_matrix.csv` và `g1_dataset_requirement_summary.json` được tạo trước khi nâng manifest nên trạng thái manifest trong audit là UPDATE_REQUIRED; kết quả verify-only sau đó xác nhận hoàn thành checksum. Figure 17–20 được tạo thành công, kiểm tra 5 checksum minh chứng đầu vào; chưa xác nhận trực quan bố cục.

G0 PENDING, G1 NOT_COMPLETED. Còn thiếu phê duyệt quyền sử dụng, cutoff/horizon, open balance, nhãn độc lập, no-match, official test và kiểm tra leakage đầy đủ. Không huấn luyện, chạy baseline chính thức hoặc tích hợp ACC-MF-04 ở giai đoạn này. Xem [README](README.md) và [báo cáo tuần 2](reports/TV4_week2_report.md) để theo dõi quy trình và kết quả.


## 12. Minh chứng review cuối tuần 2 (v0.5)

Đối chiếu 5.000 cặp với dữ liệu nguồn cho thấy 1.462 cặp trùng chính xác tập ledger tham chiếu và 3.538 cặp không giao với tham chiếu. Trong số này, 318 cặp cùng vendor và cùng tổng tiền được giữ riêng để tránh gán âm khi còn mơ hồ. Thay bằng 318 negative review thông thường từ draft train, không thay đổi pool hoặc validation/test. Còn 148 cặp cùng vendor nhưng khác tổng tiền vẫn cần review.

| Loại mẫu dự thảo | Trước xử lý | Sau xử lý |
|---|---:|---:|
| Historical positive | 1.462 | 1.462 |
| Hard negative review | 1.500 | 1.182 |
| Negative review thông thường | 2.038 | 2.356 |
| Tổng | 5.000 | 5.000 |
| Tỷ lệ hard negative trên mẫu âm dự kiến | 42,3968% | 33,4087% |

Queue cuối gồm 1.470 context train. 318 mẫu giữ riêng không phải nhãn negative đã xác minh. Tỷ lệ toàn pool vẫn là 4,5847%; tỷ lệ chính thức chưa đo được. Đã chuẩn bị phiếu review lần một cho 5.000 cặp và phiếu review độc lập cho 1.000 cặp (20%, seed 42), coi toàn bộ queue là có khả năng cần đánh giá chủ quan để lập kế hoạch bảo thủ. Phiếu không chứa selection key hoặc đáp án lịch sử. Audit phiếu trống: 0 review thực tế, 0 cặp review kép, agreement và Cohen’s Kappa = null, 0 nhãn xác minh. Không giả định rằng chuẩn bị phiếu đồng nghĩa đã review.

Các minh chứng bổ sung nằm ngoài repository, dưới `MoteML/splits/week2_source_partition/`:

- `review_evidence/`: `train_source_evidence.csv`, `source_evidence_summary.json`.
- `ambiguity_review/`: `train_review_queue.csv`, `train_selection_key.csv`, `train_source_evidence.csv`, `held_ambiguity_queue.csv`, `ambiguity_review_summary.json`.
- `independent_review/`: `reviewer1_template.csv`, `reviewer2_template.csv`, `double_review_ids.csv`, `adjudication_template.csv`, `review_plan.json`, `pending_review_audit.json`.

Audit cuối: `assessment_reports/g1_final_requirement_matrix.csv` và `assessment_reports/g1_final_requirement_summary.json`.

Schema phiếu review gồm `candidate_id`, `context_id`, `region`, `bank_date`, `bank_description`, `bank_amount`, `invoice_details` (JSON), `currency_match`, `open_balance_status`, `cutoff_status`, `reviewer_id`, `relevance_label`, `is_hard_negative`, `review_note`. Phiếu phân xử gồm `candidate_id`, `adjudicator_id`, `relevance_label`, `is_hard_negative`, `adjudication_note`. Các trường nguồn không được sửa khi nộp phiếu. Currency, open balance và cutoff vẫn UNKNOWN/UNVERIFIED/PROVISIONAL; không tự điền giá trị nghiệp vụ.

Manifest v0.5 giữ nguyên 119 file của v0.4, bổ sung 13 file minh chứng review và 2 file audit cuối. Kết quả chạy thực tế `--verify-only`: 134/134 PASS, failures = [] (43 BenchRec, 77 MoteML, 14 assessment reports). Audit cuối kiểm tra 41 file minh chứng. `UPDATE_REQUIRED` trong audit phản ánh thời điểm trước cập nhật manifest; không sửa lại báo cáo lịch sử. SHA256 xác nhận tính toàn vẹn file, không xác nhận tính đúng của nhãn hoặc nghiệm thu G1.

G0 PENDING, G1 NOT_COMPLETED; chưa huấn luyện hoặc tích hợp.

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

### Nguồn Baltimore

API: https://services1.arcgis.com/UWYHeuuJISiGmgXx/arcgis/rest/services/OpenCheckbookFY2022_Through_Present/FeatureServer/0/query. Trường nguồn gồm ID, Check_Number, Payment_Date, Supplier_Invoice_Number, Payment_Amount, Payment_Amount_split. Lấy mẫu theo ID tăng dần, kiểm tra số dòng từng nhóm qua API, đối chiếu tổng phân bổ với tổng thanh toán; loại nhóm thiếu hoặc không cân bằng và nhóm có trường cần thiết không hợp lệ. Không lưu tên nhà cung cấp trong mẫu. Bản dữ liệu được định danh bằng SHA256; quyền sử dụng cấp dataset chưa xác nhận. Giữ dữ liệu ngoài repository.


## Bổ sung phạm vi benchmark lịch sử (01/01/2027)

Theo thông tin Như Thảo cung cấp, Leader Phước đã đồng ý hướng benchmark lịch sử MoteML. Cần lưu văn bản/tin nhắn xác nhận phạm vi ngoại lệ DATA-04; chưa kiểm tra trực tiếp minh chứng này. Phạm vi nhãn là khớp chính xác nhóm hóa đơn lịch sử (1) hoặc không giao với nhóm lịch sử (0), không phải kết luận đúng/sai nghiệp vụ. Nhãn chủ quan và đánh giá độc lập không được giả lập.

Audit phạm vi kiểm tra lại ID context, ledger, entity, candidate và 5.000 nhãn train; ngưỡng số lượng và hard negative đề xuất là tiêu chí kỹ thuật benchmark. Tập draft_test 373 context đã được khảo sát, không phải holdout chưa mở; 323 context tìm được nhóm lịch sử, 50 context thiếu nhóm không được gọi là no-match. Currency, open balance, cutoff, alias ngữ nghĩa và no-match chưa xác minh. G0 PENDING, G1 NOT_COMPLETED cho tới khi có nghiệm thu đúng thẩm quyền. Không train trong bước này.

Lệnh mới: `audit_dataset_requirements.py --benchmark-scope --data-root <data-root> --output <data-root>/assessment_reports/G1_benchmark_scope_audit.json`; sau đó `build_dataset_manifest.py --benchmark-scope --data-root <data-root> --output <manifest>` nâng v0.7 lên v0.8 nếu toàn bộ checksum hợp lệ.
