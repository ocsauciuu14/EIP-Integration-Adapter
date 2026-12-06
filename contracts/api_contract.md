# API CONTRACT SPECIFICATION

## 1. Mục đích

Thống nhất cơ chế giao tiếp HTTP giữa các hệ thống nguồn, Integration Adapter và Finance System.

Các thành viên phải tuân thủ API Contract để đảm bảo khả năng tích hợp giữa các thành phần độc lập.

## 2. Địa chỉ dịch vụ

| Service | Base URL |
|---|---|
| Integration Adapter | http://localhost:8000 |
| Finance System | http://localhost:8001 |

Các địa chỉ trên là cấu hình mặc định của môi trường phát triển local.

## 3. Danh sách API

| Service | Method | Endpoint |
|---|---|---|
| Adapter | GET | /health |
| Adapter | POST | /api/messages/{source} |
| Finance | GET | /health |
| Finance | POST | /api/finance/transactions |
| Finance | GET | /api/finance/transactions |

## 4. Health Check

Cả Adapter và Finance cung cấp endpoint GET /health.

HTTP Status: 200.

Response gồm status có giá trị ok và service có giá trị adapter hoặc finance tương ứng.

Health Check chỉ xác nhận dịch vụ đang phản hồi HTTP, không mặc định xác nhận toàn bộ database và các dịch vụ phụ đang hoạt động.

## 5. API tiếp nhận thông điệp

Method: POST

Endpoint: /api/messages/{source}

| Source | Content-Type |
|---|---|
| academic | application/json |
| portal | application/xml |
| legacy | text/csv |

Request Body chứa trực tiếp nội dung thông điệp nguồn, không bọc trong một JSON trung gian.

Thông điệp sử dụng UTF-8. Adapter đọc Request Body và truyền chuỗi dữ liệu thô vào Integration Pipeline.

Mỗi request xử lý một bản ghi đăng ký học phần.

Dữ liệu mẫu được lưu tại samples/input/.

## 6. Adapter Response thành công

HTTP Status: 200.

| Field | Type | Description |
|---|---|---|
| status | string | success |
| source | string | Nguồn thông điệp |
| stages | object | Dữ liệu tại từng giai đoạn |
| finance_response | object | Phản hồi từ Finance |

Object stages gồm:

- raw_input: string.
- normalized: object.
- validated: object.
- enriched: object.
- filtered: object.

Các mô hình dữ liệu tuân thủ shared/schemas.py.

Chỉ trả về success khi Finance xác nhận đã tiếp nhận và ghi nhận giao dịch.

## 7. Adapter Response thất bại

| Field | Type | Description |
|---|---|---|
| status | string | failed |
| failed_stage | string | Giai đoạn xảy ra lỗi |
| error_code | string | Mã lỗi |
| message | string | Nội dung lỗi |
| finance_delivery | string | Trạng thái chuyển tiếp |
| stages | object | Dữ liệu các giai đoạn đã hoàn thành |

Các trường trong stages chưa được xử lý có thể được bỏ qua.

Trạng thái finance_delivery gồm:

- not_sent: Chưa gửi thông điệp.
- accepted: Finance xác nhận đã ghi nhận.
- rejected: Finance xác nhận từ chối.
- unknown: Không xác định được kết quả ghi nhận.

Không tự động kết luận Finance chưa ghi nhận khi gặp timeout hoặc mất phản hồi sau khi gửi request.

Response lỗi được trả trực tiếp dưới dạng JSON, không bọc thêm trong trường detail.

## 8. API tiếp nhận giao dịch Finance

Method: POST

Endpoint: /api/finance/transactions

Content-Type: application/json

Request Body tuân thủ mô hình FinanceMessage trong shared/schemas.py.

Dữ liệu mẫu: samples/expected/finance.json.

Finance kiểm tra dữ liệu bắt buộc, kiểu dữ liệu và công thức:

tuition_amount = credits * price_per_credit.

Finance lưu giao dịch vào database trước khi phản hồi thành công.

Response thành công gồm:

| Field | Type |
|---|---|
| status | string, giá trị accepted |
| transaction_id | integer |
| registration_id | string |
| tuition_amount | integer |

HTTP 201: Giao dịch mới được tạo.

HTTP 200: Giao dịch có cùng registration_id và cùng nội dung đã tồn tại. Trả lại giao dịch cũ, không tạo thêm giao dịch.

HTTP 409: registration_id đã tồn tại nhưng thông tin khác với giao dịch đã lưu.

HTTP 400: Request body không phải JSON hợp lệ. Finance Response sử dụng error_code INVALID_FORMAT.

HTTP 415: Content-Type không phải application/json. Finance Response sử dụng error_code UNSUPPORTED_MEDIA_TYPE.

HTTP 422: Dữ liệu FinanceMessage hoặc công thức học phí không hợp lệ.

HTTP 503: Database không khả dụng.

Finance Response lỗi sử dụng các trường status, failed_stage, error_code và message. failed_stage có giá trị finance. Với hai trường hợp trên, status có giá trị failed.

## 9. API lấy danh sách giao dịch Finance

Method: GET

Endpoint: /api/finance/transactions

HTTP Status: 200.

Response gồm:

- status: success.
- total: Tổng số giao dịch trả về.
- transactions: Danh sách giao dịch.

Mỗi giao dịch gồm transaction_id, toàn bộ các trường trong FinanceMessage và created_at.

created_at sử dụng định dạng thời gian ISO 8601, có thông tin múi giờ.

API phục vụ kiểm thử và chứng minh dữ liệu đã thực sự được Finance lưu trữ.

## 10. Quy chuẩn mã lỗi của Adapter

| HTTP Status | Error Code |
|---|---|
| 400 | UNSUPPORTED_SOURCE |
| 400 | INVALID_FORMAT |
| 415 | UNSUPPORTED_MEDIA_TYPE |
| 422 | MISSING_REQUIRED_FIELD |
| 422 | INVALID_FIELD_VALUE |
| 422 | RATE_NOT_FOUND |
| 409 | REGISTRATION_CONFLICT |
| 500 | FILTER_ERROR |
| 500 | INTERNAL_ERROR |
| 502 | FINANCE_REJECTED |
| 503 | DATABASE_ERROR |
| 503 | FINANCE_UNAVAILABLE |
| 504 | FINANCE_TIMEOUT |

UNSUPPORTED_MEDIA_TYPE được sử dụng tại tầng HTTP với failed_stage là ingress.

Các lỗi nghiệp vụ sử dụng IntegrationError trong shared/errors.py.

## 11. Quy định giao tiếp

- Adapter và Finance chạy trong hai tiến trình độc lập.
- Source Systems gửi thông điệp tới Adapter thông qua HTTP.
- Adapter gửi thông điệp đã lọc sang Finance thông qua HTTP POST.
- Không gọi trực tiếp hàm xử lý nghiệp vụ nội bộ của Finance.
- Adapter không ghi trực tiếp vào bảng giao dịch thuộc Finance.
- Finance Client đặt thời gian chờ phản hồi mặc định là 5 giây.
- Không tự động retry request trong phạm vi demo cơ bản.
- Không tiếp tục pipeline nếu Normalizer, Validator, Content Enricher hoặc Content Filter thất bại.
- Không tự ý thay đổi endpoint, cấu trúc request hoặc response khi chưa thống nhất với nhóm trưởng.
- Các thông điệp sử dụng dữ liệu giả lập.

## 12. Phân công

SV1:

- Xây dựng Adapter API.
- Điều phối Integration Pipeline.
- Chuẩn hóa HTTP Response và xử lý ngoại lệ tại Adapter.

SV2:

- Đảm bảo Content Enricher và Content Filter trả dữ liệu phù hợp với các mô hình dùng chung.
- Đảm bảo cơ sở dữ liệu đơn giá đáp ứng yêu cầu tra cứu.

SV3:

- Xây dựng Finance API.
- Xây dựng Finance Client.
- Xây dựng ba chương trình gửi thông điệp.
- Kiểm thử giao tiếp HTTP giữa các thành phần.
## 13. Quy định bổ sung Response lỗi Adapter

Áp dụng giao ước truyền trạng thái lỗi Finance
tại mục 12 của data_contract.md.

Response lỗi của Adapter phải có đầy đủ:

- status
- failed_stage
- error_code
- message
- finance_delivery
- stages

Finance Delivery có bốn trạng thái:

| Trạng thái | Ý nghĩa |
|---|---|
| not_sent | Chưa gửi thông điệp |
| rejected | Finance xác nhận từ chối |
| unknown | Chưa xác định được kết quả ghi nhận |
| accepted | Finance xác nhận đã ghi nhận |

Object stages chỉ chứa dữ liệu thực tế của
các giai đoạn đã hoàn thành.

Nếu chưa có dữ liệu, stages là dictionary rỗng.

Finance Client chịu trách nhiệm cung cấp
trạng thái lỗi cho Integration Pipeline.

Integration Pipeline chịu trách nhiệm tổng hợp
thông tin và xây dựng response lỗi.

Adapter API chịu trách nhiệm ánh xạ HTTP Status
Code và trả response cho hệ thống nguồn.

Finance API giữ nguyên cấu trúc response lỗi
gồm bốn trường cơ bản.

Không tự động gửi lại thông điệp khi xảy ra lỗi.

Không được đánh đồng unknown với not_sent
hoặc rejected.
