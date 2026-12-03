# DATA CONTRACT SPECIFICATION

## 1. Mục đích

Thống nhất giao ước trao đổi dữ liệu giữa các module của hệ thống EIP Integration Adapter, đảm bảo các thành viên có thể phát triển và kiểm thử độc lập.

## 2. Mô hình dữ liệu dùng chung

Các mô hình được định nghĩa tại shared/schemas.py:

- CanonicalMessage: Thông điệp chuẩn đã được kiểm tra.
- EnrichedMessage: Thông điệp đã bổ sung thông tin tài chính.
- FinanceMessage: Thông điệp đã được lọc để gửi Finance.

Không tự ý định nghĩa lại hoặc thay đổi các mô hình dùng chung.

## 3. Giao ước giữa các module

| File | Hàm | Đầu vào | Đầu ra | Phụ trách |
|---|---|---|---|---|
| adapter/translators/json_translator.py | translate_json | raw_data: str | dict | SV1 |
| adapter/translators/xml_translator.py | translate_xml | raw_data: str | dict | SV1 |
| adapter/translators/csv_translator.py | translate_csv | raw_data: str | dict | SV1 |
| adapter/patterns/normalizer.py | normalize | source: str, raw_data: str | dict | SV1 |
| adapter/patterns/validator.py | validate | message: dict | CanonicalMessage | SV1 |
| adapter/services/tuition_repository.py | find_rate (phương thức repository) | course_id: str, semester: str | TuitionRate hoặc None | SV2 |
| adapter/patterns/content_enricher.py | enrich | message: CanonicalMessage, repository: TuitionRateRepository | EnrichedMessage | SV2 |
| adapter/patterns/content_filter.py | filter_message | message: EnrichedMessage | FinanceMessage | SV2 |
| adapter/services/finance_client.py | send_to_finance | message: FinanceMessage | dict | SV3 |
| adapter/pipeline.py | process_message | source: str, raw_data: str, tuition_repository: TuitionRateRepository | dict | SV1 |

## 4. Quy định Normalizer

- Hỗ trợ ba nguồn: academic, portal, legacy.
- Thông điệp thô được truyền vào dưới dạng chuỗi.
- Áp dụng quy tắc ánh xạ trong contracts/data_mapping.md.
- Trả về dictionary theo cấu trúc Canonical Data Model.
- Chuyển chuỗi số tín chỉ hợp lệ từ XML và CSV thành số nguyên.
- Không làm tròn hoặc tự chuyển số thực thành số nguyên.
- Dữ liệu tín chỉ không hợp lệ được giữ để Validator phát hiện.
- Không tự gán giá trị mặc định cho trường bắt buộc bị thiếu.
- Nếu nguồn không được hỗ trợ, trả lỗi UNSUPPORTED_SOURCE.
- Nếu không thể phân tích cú pháp thông điệp, trả lỗi INVALID_FORMAT.

## 5. Quy định Data Validation

- Đầu vào là dictionary từ Normalizer.
- Sử dụng CanonicalMessage để kiểm tra dữ liệu.
- Nếu thành công, trả về đối tượng CanonicalMessage.
- Trường bắt buộc bị thiếu, null hoặc rỗng trả lỗi MISSING_REQUIRED_FIELD.
- Trường có kiểu hoặc giá trị không hợp lệ trả lỗi INVALID_FIELD_VALUE.
- Dừng pipeline nếu dữ liệu không hợp lệ.

## 6. Quy định Content Enricher

- Nhận đối tượng CanonicalMessage.
- Tra cứu đơn giá theo course_id và semester thông qua TuitionRateRepository.
- Bổ sung price_per_credit, tuition_amount và currency.
- tuition_amount = credits * price_per_credit.
- Đơn vị tiền tệ là VND.
- Không thay đổi dữ liệu nghiệp vụ ban đầu.
- Trả về đối tượng EnrichedMessage.
- Không tìm thấy đơn giá: RATE_NOT_FOUND.
- Lỗi truy cập cơ sở dữ liệu: DATABASE_ERROR.

## 7. Quy định Content Filter

- Nhận đối tượng EnrichedMessage.
- Giữ lại các trường được định nghĩa trong FinanceMessage.
- Loại bỏ student_name và email.
- Không thay đổi giá trị của các trường được giữ lại.
- Trả về đối tượng FinanceMessage.
- Nếu không tạo được FinanceMessage, trả lỗi FILTER_ERROR.

## 8. Quy định Finance Client

- Nhận đối tượng FinanceMessage.
- Chuyển đổi sang JSON và gửi HTTP POST đến Finance Service.
- Không gọi trực tiếp hàm nghiệp vụ nội bộ của Finance.
- Kiểm tra phản hồi HTTP và trả về dictionary khi Finance chấp nhận thông điệp.
- Xử lý FINANCE_UNAVAILABLE, FINANCE_REJECTED, REGISTRATION_CONFLICT và FINANCE_TIMEOUT.
- Không tự động gửi lại thông điệp khi chưa có cơ chế chống ghi nhận trùng.
- Endpoint và cấu trúc HTTP được định nghĩa trong API Contract.

## 9. Quy định Integration Pipeline

Thực hiện tuần tự:

1. Normalizer.
2. Data Validation.
3. Content Enricher.
4. Content Filter.
5. Finance Client.

Pipeline lưu lại kết quả của từng giai đoạn để phục vụ kiểm thử và trình bày demo.

Khi một giai đoạn thất bại, không tiếp tục thực hiện các giai đoạn phía sau.

Các lỗi nghiệp vụ được biểu diễn bằng IntegrationError trong shared/errors.py.

Nếu lỗi xảy ra trước khi gọi Finance, có thể khẳng định thông điệp chưa được gửi. Nếu Finance đã được gọi nhưng hết thời gian chờ, không được tự kết luận rằng Finance chưa ghi nhận giao dịch.

## 10. Quy định truy cập dữ liệu phụ

TuitionRateRepository được định nghĩa tại shared/contracts.py.

Phương thức find_rate nhận course_id và semester.

Kết quả thành công gồm:

- price_per_credit: int, lớn hơn 0.
- currency: VND.

Nếu không tìm thấy dữ liệu, trả về None.

Lỗi kết nối hoặc truy vấn database phải được phân biệt với trường hợp không tìm thấy bản ghi.

## 11. Quy định làm việc chung

- Không thay đổi tên hàm, tham số hoặc kiểu trả về khi chưa thống nhất với nhóm trưởng.
- Không tự ý thay đổi các mô hình trong shared/schemas.py.
- Không tự ý thay đổi dữ liệu mẫu trong samples/expected/.
- Kiểm thử module độc lập trước khi tích hợp.
- Sử dụng IntegrationError để thống nhất xử lý ngoại lệ.
- Dữ liệu trao đổi giữa các dịch vụ độc lập sử dụng HTTP API.
- Tất cả dữ liệu thử nghiệm là dữ liệu giả lập.