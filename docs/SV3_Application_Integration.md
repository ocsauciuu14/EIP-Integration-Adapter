# SV3 - Application Integration

## 1. Phạm vi công việc

SV3 phụ trách các module sau:

| File | Trách nhiệm |
|---|---|
| `sources/sender_common.py` | Logic dùng chung cho ba chương trình gửi thông điệp |
| `sources/academic.py` | Gửi JSON từ Academic System |
| `sources/portal.py` | Gửi XML từ Student Portal |
| `sources/legacy.py` | Gửi CSV từ Legacy System |
| `finance/repository.py` | Truy vấn và ghi bảng `transactions` |
| `finance/main.py` | Finance API (FastAPI) |
| `adapter/services/finance_client.py` | HTTP client gửi thông điệp sang Finance |
| `postman/Finance_API.postman_collection.json` | Postman Collection kiểm thử Finance API |

SV3 không triển khai Normalizer, Content Enricher, Content Filter hay Adapter API. Các module đó thuộc phạm vi SV1 và SV2.

## 2. Ba chương trình gửi thông điệp

### 2.1. Nguyên tắc chung

Cả ba chương trình dùng chung `sources/sender_common.py`:

- Đọc file mẫu với mã hóa UTF-8 theo đường dẫn tương đối tính từ thư mục gốc dự án.
- Gửi nguyên văn thông điệp thô, không bọc trong JSON trung gian.
- Đặt `Content-Type` đúng theo từng nguồn.
- Gửi bằng HTTPX với timeout lấy từ `shared/config.py`.
- Không tự động retry.

### 2.2. Bảng điều hướng

| Chương trình | Source | Content-Type | File mẫu | Endpoint |
|---|---|---|---|---|
| `sources/academic.py` | academic | application/json | `samples/input/academic.json` | POST `/api/messages/academic` |
| `sources/portal.py` | portal | application/xml | `samples/input/portal.xml` | POST `/api/messages/portal` |
| `sources/legacy.py` | legacy | text/csv | `samples/input/legacy.csv` | POST `/api/messages/legacy` |

### 2.3. Kết quả trả về

`sender_common.send_message` trả về dictionary gồm:

| Trường | Ý nghĩa |
|---|---|
| `ok` | True nếu HTTP 2xx |
| `source` | Tên nguồn |
| `error` | `TIMEOUT`, `CONNECTION_ERROR`, `HTTP_ERROR`, `FILE_ERROR` hoặc None |
| `message` | Mô tả lỗi |
| `http_status` | HTTP Status Code, None nếu chưa gửi được |
| `response` | Nội dung JSON hoặc text thô từ Adapter |

Chương trình trả exit code 0 khi thành công, 1 khi thất bại.

## 3. Finance Repository

### 3.1. Trách nhiệm

`finance/repository.py` chỉ xử lý dữ liệu, không chứa logic nghiệp vụ HTTP.

| Phương thức | Đầu vào | Đầu ra |
|---|---|---|
| `create_transaction` | Dictionary FinanceMessage | `(giao_dịch, đã_tồn_tại)` |
| `list_transactions` | Không | Danh sách giao dịch, mới nhất trước |
| `find_transaction` | `registration_id` | Giao dịch hoặc None |

### 3.2. Phân biệt lỗi

Repository phân biệt rõ hai trường hợp:

| Tình huống | Kết quả |
|---|---|
| `registration_id` không tồn tại | Ghi giao dịch mới |
| `registration_id` tồn tại, nội dung giống | Trả giao dịch cũ, không ghi thêm |
| `registration_id` tồn tại, nội dung khác | Ném `TransactionConflict` |
| Lỗi truy vấn hoặc kết nối | Ném `FinanceRepositoryError` |

### 3.3. Quy tắc SQLite

- Dùng `sqlite3` với truy vấn có tham số.
- Mỗi lần gọi mở và đóng kết nối riêng.
- Ghi dữ liệu dùng transaction, rollback khi gặp lỗi.
- Đường dẫn database lấy từ `shared/config.py`.
- Không tự ý sửa schema. Schema do `database/init_finance.sql` quy định.

## 4. Finance API

### 4.1. Endpoint

| Method | Endpoint | Chức năng |
|---|---|---|
| GET | `/health` | Kiểm tra dịch vụ đang phản hồi HTTP |
| POST | `/api/finance/transactions` | Ghi nhận giao dịch học phí |
| GET | `/api/finance/transactions` | Lấy danh sách giao dịch |

### 4.2. Luồng xử lý POST

```mermaid
flowchart TD
    A[Request JSON] --> B{FinanceMessage hop le?}
    B -->|Khong| C[422 INVALID_FIELD_VALUE]
    B -->|Co| D{cong thuc hoc phi dung?}
    D -->|Khong| C
    D -->|Co| E{da ton tai?}
    E -->|Khong| F[INSERT transaction]
    F --> G[201 accepted]
    E -->|Co, cung noi dung| H[200 accepted]
    E -->|Co, khac noi dung| I[409 REGISTRATION_CONFLICT]
    F -->|Loi database| J[503 DATABASE_ERROR]
```

### 4.3. Mã HTTP

| HTTP | Ý nghĩa |
|---|---|
| 201 | Giao dịch mới được tạo |
| 200 | Giao dịch trùng lặp cùng nội dung, trả giao dịch cũ |
| 409 | `registration_id` đã tồn tại nhưng thông tin khác |
| 400 | Request body không phải JSON hợp lệ (`INVALID_FORMAT`) |
| 415 | Content-Type không phải `application/json` (`UNSUPPORTED_MEDIA_TYPE`) |
| 422 | Dữ liệu FinanceMessage hoặc công thức học phí không hợp lệ |
| 503 | Database không khả dụng |

### 4.4. Cấu trúc response

Thành công:

```json
{
    "status": "accepted",
    "transaction_id": 1,
    "registration_id": "REG001",
    "tuition_amount": 1500000
}
```

Thất bại (đúng bốn trường cơ bản):

```json
{
    "status": "failed",
    "failed_stage": "finance",
    "error_code": "INVALID_FIELD_VALUE",
    "message": "..."
}
```

## 5. Finance Client

### 5.1. Trách nhiệm

`adapter/services/finance_client.py` gửi FinanceMessage tới `POST /api/finance/transactions` bằng HTTPX.

Finance Client chỉ xác nhận thành công khi đồng thời thỏa mãn:

- HTTP Status Code là 200 hoặc 201.
- Response có `status` bằng `accepted`.
- `transaction_id` là số nguyên hợp lệ.
- `registration_id` khớp thông điệp đã gửi.
- `tuition_amount` khớp thông điệp đã gửi.

### 5.2. Bảng trạng thái lỗi

Theo `contracts/data_contract.md` mục 12.2:

| Tình huống | Error Code | Finance Delivery |
|---|---|---|
| Chắc chắn chưa gửi được request | `FINANCE_UNAVAILABLE` | `not_sent` |
| Timeout | `FINANCE_TIMEOUT` | `unknown` |
| Mất kết nối sau khi có thể đã gửi | `FINANCE_UNAVAILABLE` | `unknown` |
| HTTP 400, response xác nhận `INVALID_FORMAT` | `FINANCE_REJECTED` | `rejected` |
| HTTP 415, response xác nhận `UNSUPPORTED_MEDIA_TYPE` | `FINANCE_REJECTED` | `rejected` |
| HTTP 409 | `REGISTRATION_CONFLICT` | `rejected` |
| HTTP 422 | `FINANCE_REJECTED` | `rejected` |
| HTTP 503 | `FINANCE_REJECTED` | `rejected` |
| Response không hợp lệ | `FINANCE_REJECTED` | `unknown` |

Mọi lỗi đều phát sinh `IntegrationError` với `stage` là `finance`.

### 5.3. Nguyên tắc an toàn

- Không tự động retry request.
- Không gọi trực tiếp hàm nghiệp vụ nội bộ của Finance.
- Không kết luận giao dịch bị từ chối chỉ dựa vào HTTP Status Code.
- Không đánh đồng `unknown` với `not_sent` hoặc `rejected`.

## 6. Postman Collection

File `postman/Finance_API.postman_collection.json` gồm 13 request: 7 request Finance và 6 request Adapter. Các request kiểm tra status code cùng các trường response quan trọng; request tạo giao dịch Finance sinh mã đăng ký thử nghiệm mới khi chạy.

| Request | Kỳ vọng |
|---|---|
| Health Check | 200 |
| Tạo giao dịch học phí mới | 201 |
| Giao dịch trùng lặp - cùng nội dung | 200 |
| Xung đột - cùng registration_id khác nội dung | 409 |
| Dữ liệu không hợp lệ - thiếu trường bắt buộc | 422 |
| Công thức học phí sai | 422 |
| Lấy danh sách giao dịch | 200 |
| Adapter Health Check | 200 |
| Academic JSON | 200 |
| Portal XML | 200 |
| Legacy CSV | 200 |
| Adapter - thiếu student_id | 422 |
| Adapter - không tìm thấy đơn giá | 422 |

## 7. Kiểm thử

### 7.1. Lệnh chạy trên Windows

```cmd
call .venv\Scripts\activate.bat && python -m pytest -q --basetemp=D:\EIP_Test_Temp\run_%RANDOM%_%RANDOM% -p no:cacheprovider
```

### 7.2. Kết quả tích hợp hiện tại

Trên Python 3.12.9, toàn bộ suite tích hợp có **262 passed, 0 failed, 0 errors, 0 skipped**. Pytest phát một cảnh báo Starlette/httpx deprecation; không tự động nâng cấp thư viện chỉ để loại bỏ cảnh báo này.

Bảng dưới đây là thống kê bộ test SV3 trước khi merge, không phải tổng số test tích hợp hiện tại:

| File test | Số test | Phạm vi |
|---|---|---|
| `tests/test_sources.py` | 13 | Ba chương trình gửi, dùng FakeClient |
| `tests/test_finance.py` | 15 | Repository và Finance API, dùng database thử nghiệm `tmp_path` |
| `tests/test_finance_client.py` | 12 | Finance Client, dùng FakeClient |

Tổng cộng: 40 test, tất cả PASS.

### 7.3. Ghi chú

- Test không cần Adapter hay Finance đang chạy.
- Test ghi dữ liệu dùng database thử nghiệm riêng trong `tmp_path`, không ảnh hưởng `database/finance.db`.
- Không sửa dữ liệu mẫu hoặc kết quả mong đợi trong `samples/`.

## 8. Mức độ tuân thủ giao ước

| Giao ước | Mức độ |
|---|---|
| Endpoint và HTTP Status Code | Tuân thủ hoàn toàn |
| Cấu trúc response lỗi bốn trường | Tuân thủ hoàn toàn |
| Công thức `tuition_amount = credits * price_per_credit` | Tuân thủ hoàn toàn |
| Xử lý giao dịch trùng lặp | Tuân thủ hoàn toàn |
| Quy tắc `finance_delivery` | Tuân thủ hoàn toàn |
| Không sửa file dùng chung | Tuân thủ hoàn toàn |
| Không thêm thư viện ngoài `requirements.txt` | Tuân thủ hoàn toàn |

## 9. Tình trạng sau khi tích hợp

Các module SV1, SV2 và SV3 đã có trên nhánh `develop`; `docs/RUN_GUIDE.md` mô tả cách khởi chạy Adapter và Finance, gửi thông điệp từ ba source và chạy Postman Collection. Việc xây dựng Frontend nằm ngoài phạm vi SV3.
