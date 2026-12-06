\# TÀI LIỆU KỸ THUẬT PHÂN HỆ DATA INTEGRATION (SV2)



\## 1. Phạm vi nhiệm vụ (`feature/enricher`)

\- `adapter/services/tuition\_repository.py`: Truy vấn đơn giá tín chỉ từ `database/adapter.db`.

\- `adapter/patterns/content\_enricher.py`: Cài đặt \*\*Content Enricher\*\* bổ sung đơn giá và tính học phí.

\- `adapter/patterns/content\_filter.py`: Cài đặt \*\*Content Filter\*\* lọc trường dư thừa trước khi gửi Finance.

\- `tests/test\_tuition\_repository.py`, `tests/test\_content\_enricher.py`, `tests/test\_content\_filter.py`: Bộ kiểm thử đơn vị Pytest (14 test cases).



\## 2. Luồng xử lý dữ liệu

`CanonicalMessage` -> \*\*Content Enricher\*\* (tra cứu `SqliteTuitionRateRepository`) -> `EnrichedMessage` -> \*\*Content Filter\*\* -> `FinanceMessage`



\- \*\*Content Enricher (`enrich`):\*\* Tra cứu `(course\_id, semester)` trong bảng `tuition\_rates`, tính `tuition\_amount = credits \* price\_per\_credit`, giữ nguyên thông tin gốc và gắn `currency = "VND"`.

\- \*\*Content Filter (`filter\_message`):\*\* Loại bỏ `student\_name`, `email`; chỉ giữ lại đúng 8 trường của `FinanceMessage`.



\## 3. Xử lý ngoại lệ (`IntegrationError`)

| Tình huống | `failed\_stage` | `error\_code` | `finance\_delivery` |

| :--- | :--- | :--- | :--- |

| Không tìm thấy đơn giá | `content\_enricher` | `RATE\_NOT\_FOUND` | `None` |

| Thiếu file DB hoặc lỗi truy vấn `sqlite3` | `content\_enricher` | `DATABASE\_ERROR` | `None` |

| Lỗi tạo mô hình `FinanceMessage` | `content\_filter` | `FILTER\_ERROR` | `None` |



\## 4. Kiểm thử độc lập

Chạy `python -m pytest -v` tại thư mục gốc sau khi kích hoạt `.venv` và chạy `python -m database.init\_db`.



