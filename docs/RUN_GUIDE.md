# Hướng dẫn cài đặt và chạy Backend

Backend gồm ba tiến trình: các chương trình nguồn gửi thông điệp tới Integration Adapter, Adapter chuẩn hóa và bổ sung dữ liệu rồi gọi Finance qua HTTP. Adapter và Finance dùng hai database SQLite riêng.

```mermaid
flowchart LR
    S[Academic JSON / Portal XML / Legacy CSV] -->|HTTP| A[Integration Adapter :8000]
    A --> DB1[(adapter.db)]
    A -->|HTTP POST| F[Finance System :8001]
    F --> DB2[(finance.db)]
```

## 1. Yêu cầu

- Windows PowerShell hoặc CMD.
- Python 3.12.
- Dependencies được khóa trong `requirements-lock.txt`.

## 2. Cài đặt lần đầu

```powershell
git clone https://github.com/ocsauciuu14/EIP-Integration-Adapter.git
cd EIP-Integration-Adapter
git checkout develop
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
```

Tạo `.env` nếu cần cấu hình địa chỉ, cổng, timeout hoặc database:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Các giá trị mặc định: Adapter `127.0.0.1:8000`, Finance `127.0.0.1:8001`, `database/adapter.db`, `database/finance.db`, timeout HTTP 5 giây. Có thể cấu hình bằng các biến `ADAPTER_HOST`, `ADAPTER_PORT`, `ADAPTER_BASE_URL`, `ADAPTER_DB_PATH`, `FINANCE_HOST`, `FINANCE_PORT`, `FINANCE_BASE_URL`, `FINANCE_DB_PATH` và `HTTP_TIMEOUT`.

## 3. Khởi tạo và kiểm tra SQLite

Khởi tạo hai database theo schema hiện có và seed đơn giá:

```powershell
.\.venv\Scripts\python.exe -m database.init_db
.\.venv\Scripts\python.exe -m tests.check_database
```

`database.init_db` tạo bảng nếu chưa có và thêm seed còn thiếu; lệnh này không xóa giao dịch hiện hữu. Không xóa hoặc thay database đang dùng nếu chưa chủ động sao lưu.

## 4. Kiểm tra nền tảng

```powershell
.\.venv\Scripts\python.exe -m tests.check_environment
.\.venv\Scripts\python.exe -m tests.check_schemas
.\.venv\Scripts\python.exe -m tests.check_samples
.\.venv\Scripts\python.exe -m tests.check_contracts
.\.venv\Scripts\python.exe -m tests.check_database
```

## 5. Chạy toàn bộ kiểm thử

Trong CMD, dùng thư mục tạm chuyên dụng để tránh lỗi quyền Windows và tắt pytest cache:

```cmd
call .venv\Scripts\activate.bat && python -m pytest -q --basetemp=D:\EIP_Test_Temp\run_%RANDOM%_%RANDOM% -p no:cacheprovider
```

Kết quả kiểm thử gần nhất được ghi trong README và `docs/SV3_Application_Integration.md`.

## 6. Khởi chạy Finance và Adapter

Mở terminal thứ nhất tại thư mục gốc:

```powershell
.\.venv\Scripts\python.exe -m finance.main
```

Mở terminal thứ hai:

```powershell
.\.venv\Scripts\python.exe -m adapter.main
```

Adapter mặc định sử dụng `SqliteTuitionRateRepository` với đường dẫn từ `shared/config.py`. Kiểm tra hai dịch vụ:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8001/health
```

## 7. API

| Service | Method | Endpoint | Mục đích |
|---|---|---|---|
| Adapter | GET | `/health` | Health check |
| Adapter | POST | `/api/messages/academic` | Nhận JSON (`application/json`) |
| Adapter | POST | `/api/messages/portal` | Nhận XML (`application/xml`) |
| Adapter | POST | `/api/messages/legacy` | Nhận CSV (`text/csv`) |
| Finance | GET | `/health` | Health check |
| Finance | POST | `/api/finance/transactions` | Tạo hoặc kiểm tra giao dịch idempotent |
| Finance | GET | `/api/finance/transactions` | Liệt kê giao dịch đã lưu |

Adapter trả HTTP 200 khi Finance xác nhận giao dịch; lỗi đầu vào, đơn giá, Finance hoặc response được trả theo API Contract cùng `finance_delivery` và các stage đã hoàn thành. Finance trả HTTP 400 cho JSON sai cú pháp, 415 cho Content-Type không hỗ trợ, 409 cho xung đột, 422 cho dữ liệu không hợp lệ và 503 khi database không khả dụng.

## 8. Gửi thông điệp từ ba hệ thống nguồn

Khi cả hai dịch vụ đang chạy, mở terminal thứ ba và lần lượt chạy:

```powershell
.\.venv\Scripts\python.exe -m sources.academic
.\.venv\Scripts\python.exe -m sources.portal
.\.venv\Scripts\python.exe -m sources.legacy
```

Mỗi lệnh gửi file mẫu trong `samples/input/` qua HTTP tới Adapter. Ba mẫu dùng cùng registration ID và cùng nội dung canonical; Finance ghi một giao dịch, các lần gửi trùng nội dung trả lại giao dịch cũ.

## 9. Sử dụng Postman

1. Mở Postman, chọn **Import** và chọn `postman/Finance_API.postman_collection.json`.
2. Chọn collection **EIP Integration Adapter - Finance API**.
3. Kiểm tra `finance_base_url` là `http://127.0.0.1:8001` và `adapter_base_url` là `http://127.0.0.1:8000`.
4. Chạy collection hoặc chọn từng request. Các test script kiểm tra status code và trường response.

Collection có 7 request Finance và 6 request Adapter: health check, ba định dạng nguồn, thiếu `student_id`, và không tìm thấy đơn giá. Finance phải chạy cho các request Finance; cả Adapter và Finance phải chạy cho các request Adapter. Request Health Check khởi tạo registration ID thử nghiệm mới; khi chạy riêng các request giao dịch, hãy chạy Health Check trước. Chạy lại cả collection tạo ID mới để tránh xung đột dữ liệu giữa các lần chạy.

## 10. Xem giao dịch

```powershell
Invoke-RestMethod http://127.0.0.1:8001/api/finance/transactions
```

Finance trả danh sách giao dịch gồm `transaction_id`, các trường `FinanceMessage` và `created_at`.

## 11. Xóa dữ liệu demo

**Cảnh báo: lệnh dưới đây xóa toàn bộ giao dịch trong database Finance được cấu hình. Chỉ chạy nếu bạn chủ động muốn xóa dữ liệu; hãy sao lưu trước.**

```powershell
.\.venv\Scripts\python.exe -c "import sqlite3; from shared.config import FINANCE_DB_PATH; connection=sqlite3.connect(FINANCE_DB_PATH); connection.execute('delete from transactions'); connection.commit(); connection.close()"
```

## 12. Tài liệu liên quan

- [README](../README.md)
- [Data Mapping](../contracts/data_mapping.md)
- [Data Contract](../contracts/data_contract.md)
- [API Contract](../contracts/api_contract.md)
- [SV2 Data Integration](SV2_Data_Integration.md)
- [SV3 Application Integration](SV3_Application_Integration.md)
