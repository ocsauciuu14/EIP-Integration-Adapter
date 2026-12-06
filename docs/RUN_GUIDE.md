# Hướng dẫn cài đặt và chạy demo

Tài liệu dành cho SV3 - Application Integration. Hệ thống đầy đủ gồm ba tiến trình độc lập:

```mermaid
flowchart LR
    S[Source Systems] -->|HTTP| A[Integration Adapter :8000]
    A -->|HTTP POST| F[Finance System :8001]
    A --> DB1[(adapter.db)]
    F --> DB2[(finance.db)]
```

## 1. Yêu cầu môi trường

- Python 3.12
- Không cần PostgreSQL, MySQL hay DBeaver

## 2. Cài đặt lần đầu

```powershell
git clone https://github.com/ocsauciuu14/EIP-Integration-Adapter.git
cd EIP-Integration-Adapter
git checkout feature/finance

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements-lock.txt
python -m pip check
```

## 3. Tạo file cấu hình

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Các biến quan trọng trong `.env`:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `ADAPTER_PORT` | 8000 | Port của Integration Adapter |
| `FINANCE_PORT` | 8001 | Port của Finance System |
| `ADAPTER_BASE_URL` | http://127.0.0.1:8000 | Adapter dùng để gửi thông điệp đi |
| `FINANCE_BASE_URL` | http://127.0.0.1:8001 | Finance dùng để nhận thông điệp |
| `ADAPTER_DB_PATH` | database/adapter.db | Database đơn giá tín chỉ |
| `FINANCE_DB_PATH` | database/finance.db | Database giao dịch học phí |
| `HTTP_TIMEOUT` | 5 | Thời gian chờ HTTP, tính bằng giây |

## 4. Khởi tạo cơ sở dữ liệu

```powershell
python -m database.init_db
```

Tạo hai file:

- `database/adapter.db` chứa bảng `tuition_rates`.
- `database/finance.db` chứa bảng `transactions`.

Kiểm tra lại:

```powershell
python -m tests.check_database
```

## 5. Kiểm tra nền tảng dùng chung

```powershell
python -m tests.check_schemas
python -m tests.check_samples
python -m tests.check_contracts
python -m tests.check_database
python -m tests.check_environment
```

## 6. Chạy kiểm thử

```powershell
python -m pytest -q
```

Toàn bộ test chạy độc lập, không cần Adapter hay Finance đang chạy.

## 7. Chạy Finance System

Mở terminal thứ nhất:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn finance.main:app --host 127.0.0.1 --port 8001
```

Kiểm tra:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8001/health
```

Kết quả:

```json
{
    "status": "ok",
    "service": "finance"
}
```

## 8. Chạy Integration Adapter

Mở terminal thứ hai. Phần này thuộc phạm vi SV1, hiện chưa có trong nhánh `feature/finance`:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn adapter.main:app --host 127.0.0.1 --port 8000
```

## 9. Gửi thông điệp từ hệ thống nguồn

Mở terminal thứ ba:

```powershell
.\.venv\Scripts\Activate.ps1

python -m sources.academic
python -m sources.portal
python -m sources.legacy
```

Mỗi lệnh đọc file mẫu tương ứng trong `samples/input/` và gửi tới Adapter.

| Lệnh | Nguồn | Content-Type | File mẫu |
|---|---|---|---|
| `python -m sources.academic` | academic | application/json | `samples/input/academic.json` |
| `python -m sources.portal` | portal | application/xml | `samples/input/portal.xml` |
| `python -m sources.legacy` | legacy | text/csv | `samples/input/legacy.csv` |

Khi Adapter chưa chạy, chương trình báo lỗi kết nối và trả exit code 1.

## 10. Kiểm tra Finance bằng Postman

1. Mở Postman và chọn **Import**.
2. Chọn file `postman/Finance_API.postman_collection.json`.
3. Import collection `EIP Integration Adapter - Finance API`.
4. Bấm **Run** trên collection.

Collection gồm bảy request kiểm tra các nhánh xử lý của Finance API.

## 11. Kiểm tra Finance bằng lệnh

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8001/api/finance/transactions
```

Kết quả:

```json
{
    "status": "success",
    "total": 1,
    "transactions": [
        {
            "transaction_id": 1,
            "registration_id": "REG001",
            "student_id": "SV001",
            "course_id": "INT1306",
            "credits": 3,
            "semester": "2026-1",
            "price_per_credit": 500000,
            "tuition_amount": 1500000,
            "currency": "VND",
            "created_at": "2026-12-06T07:48:37.891Z"
        }
    ]
}
```

## 12. Xem lịch sử giao dịch trực tiếp

```powershell
python -c "import sqlite3; from shared.config import FINANCE_DB_PATH; c=sqlite3.connect(FINANCE_DB_PATH); [print(r) for r in c.execute('select * from transactions')]"
```

## 13. Xử lý sự cố

### Không kết nối được Finance

Thông báo `CONNECTION_ERROR` hoặc `FINANCE_UNAVAILABLE` nghĩa là Finance chưa chạy. Kiểm tra:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8001/health
```

### Không tìm thấy module httpx

Đang dùng nhầm Python của hệ thống. Chạy lệnh sau trước khi chạy chương trình:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Database chưa được khởi tạo

```powershell
python -m database.init_db
```

### Giao dịch trùng lặp

Finance trả HTTP 200 và giữ nguyên giao dịch cũ khi nội dung giống hệt. Trả HTTP 409 khi cùng `registration_id` nhưng nội dung khác.

### Xóa dữ liệu giao dịch để demo lại

```powershell
python -c "import sqlite3; from shared.config import FINANCE_DB_PATH; c=sqlite3.connect(FINANCE_DB_PATH); c.execute('delete from transactions'); c.commit()"
```

## 14. Quy trình Git

```powershell
git status
git add <file>
git commit -m "<noi dung tieng Viet>"
git push origin feature/finance
```

Không commit `.env`, `.venv/`, file SQLite, `__pycache__/` và file `.pyc`.
