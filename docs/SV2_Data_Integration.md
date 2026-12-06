# Tài liệu kỹ thuật phân hệ Data Integration (SV2)

## 1. Phạm vi nhiệm vụ (`feature/enricher`)

- `adapter/services/tuition_repository.py`: truy vấn đơn giá tín chỉ từ `database/adapter.db`.
- `adapter/patterns/content_enricher.py`: cài đặt Content Enricher để bổ sung đơn giá và tính học phí.
- `adapter/patterns/content_filter.py`: cài đặt Content Filter để lọc trường dư thừa trước khi gửi Finance.
- `tests/test_tuition_repository.py`, `tests/test_content_enricher.py`, `tests/test_content_filter.py`: kiểm thử Repository, Enricher và Filter.

## 2. Luồng xử lý dữ liệu

`CanonicalMessage` → **Content Enricher** (tra cứu `SqliteTuitionRateRepository`) → `EnrichedMessage` → **Content Filter** → `FinanceMessage`

- **Content Enricher (`enrich`)** tra cứu `(course_id, semester)`, tính `tuition_amount = credits * price_per_credit`, giữ nguyên dữ liệu gốc và gán `currency = "VND"`.
- Đơn giá phải là số nguyên dương và tiền tệ phải là `VND`. Dữ liệu đơn giá không hợp lệ tạo `IntegrationError` với mã `DATABASE_ERROR`.
- **Content Filter (`filter_message`)** loại bỏ `student_name` và `email`, chỉ giữ đúng tám trường của `FinanceMessage`.

## 3. Xử lý ngoại lệ (`IntegrationError`)

| Tình huống | `failed_stage` | `error_code` | `finance_delivery` |
|---|---|---|---|
| Không tìm thấy đơn giá | `content_enricher` | `RATE_NOT_FOUND` | `None` |
| Thiếu database, lỗi truy vấn SQLite hoặc dữ liệu đơn giá không hợp lệ | `content_enricher` | `DATABASE_ERROR` | `None` |
| Lỗi tạo mô hình FinanceMessage | `content_filter` | `FILTER_ERROR` | `None` |

Response lỗi không chứa đường dẫn database hoặc chi tiết ngoại lệ SQLite. Chi tiết kỹ thuật được ghi qua logging nội bộ.

## 4. Kiểm thử độc lập

Chạy trong môi trường `.venv` bằng Python 3.12:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_tuition_repository.py tests\test_content_enricher.py tests\test_content_filter.py -q
```

Kết quả nghiệm thu hiện tại: **31 passed**. Các test Repository và Enricher sử dụng database thử nghiệm riêng; không ghi vào database mặc định.
