# EIP Integration Adapter

## 1. Giới thiệu đề tài

- Môn học: Nhập môn tích hợp hệ thống.
- Chủ đề 11: Chuẩn hóa và chuyển đổi thông điệp bằng Enterprise Integration Patterns.
- Số lượng thành viên: 3.

Dự án xây dựng một hệ thống tích hợp trung gian có khả năng tiếp nhận thông điệp từ nhiều hệ thống nguồn với các định dạng khác nhau, chuẩn hóa dữ liệu, bổ sung thông tin cần thiết và chuyển tiếp thông điệp đến hệ thống Finance.

Toàn bộ dữ liệu trong dự án là dữ liệu giả lập phục vụ học tập.

## 2. Mục tiêu

- Tiếp nhận thông điệp JSON, XML và CSV.
- Chuẩn hóa dữ liệu về Canonical Data Model.
- Kiểm tra tính hợp lệ của dữ liệu.
- Bổ sung đơn giá tín chỉ và tính học phí.
- Loại bỏ các trường dữ liệu không cần thiết.
- Chuyển tiếp thông điệp đến Finance thông qua HTTP.
- Xử lý ngoại lệ và kiểm thử quá trình tích hợp.

## 3. Kiến trúc hệ thống

```mermaid
flowchart TD
    A[Academic - JSON] --> D[Integration Adapter]
    B[Student Portal - XML] --> D
    C[Legacy - CSV] --> D

    D --> E[Normalizer]
    E --> F[Data Validation]
    F --> G[Content Enricher]

    DB1[(Adapter SQLite)] --> G

    G --> H[Content Filter]
    H --> I[Finance Client]
    I -->|HTTP POST| J[Finance System]

    J --> DB2[(Finance SQLite)]
```

Adapter và Finance là hai dịch vụ độc lập, giao tiếp với nhau thông qua HTTP API.

Mỗi dịch vụ sử dụng một cơ sở dữ liệu SQLite riêng biệt.

## 4. Công nghệ sử dụng

| Công nghệ | Mục đích |
|---|---|
| Python 3.12 | Ngôn ngữ lập trình |
| FastAPI | Xây dựng REST API |
| SQLite | Lưu trữ dữ liệu |
| Pydantic | Mô hình và kiểm tra dữ liệu |
| HTTPX | Giao tiếp HTTP |
| Uvicorn | Khởi chạy API Server |
| Pytest | Kiểm thử tự động |
| Postman | Kiểm thử API |
| GitHub | Quản lý mã nguồn |

## 5. Cấu trúc dự án

```text
EIP-Integration-Adapter/
├── adapter/
│   ├── translators/
│   ├── patterns/
│   └── services/
├── contracts/
├── database/
├── docs/
├── finance/
├── postman/
├── samples/
│   ├── input/
│   ├── expected/
│   └── invalid/
├── shared/
├── sources/
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
├── requirements-lock.txt
└── README.md
```

## 6. Phân công công việc

### SV1 - Nhóm trưởng

- Thiết kế kiến trúc hệ thống.
- Xây dựng nền tảng dùng chung.
- Canonical Data Model.
- Data Mapping và các Contract.
- Khởi tạo cơ sở dữ liệu.
- Message Translator.
- Normalizer.
- Data Validation.
- Integration Pipeline.
- Adapter API.
- Tích hợp và nghiệm thu hệ thống.

Nhánh làm việc: feature/normalizer.

### SV2 - Data Integration

- Tuition Repository.
- Content Enricher.
- Content Filter.
- Xử lý ngoại lệ liên quan đến dữ liệu.
- Kiểm thử các module phụ trách.
- Viết tài liệu kỹ thuật.

Nhánh làm việc: feature/enricher.

### SV3 - Application Integration

- Academic Sender.
- Student Portal Sender.
- Legacy Sender.
- Finance Repository.
- Finance API.
- Finance HTTP Client.
- Xử lý giao dịch trùng lặp.
- Postman Collection.
- Kiểm thử API.
- Hướng dẫn cài đặt và chạy demo.

Nhánh làm việc: feature/finance.

Mỗi thành viên chịu trách nhiệm kiểm thử và giải
thích được mã nguồn thuộc phạm vi của mình.

## 7. Hướng dẫn cài đặt

### 7.1. Clone repository

```powershell
git clone https://github.com/ocsauciuu14/EIP-Integration-Adapter.git

cd EIP-Integration-Adapter

git fetch origin
```

Chuyển sang nhánh được phân công sau khi nhóm
trưởng đã tạo các nhánh trên GitHub.

### 7.2. Tạo môi trường ảo

Yêu cầu Python 3.12.

```powershell
python --version

python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### 7.3. Cài đặt thư viện

```powershell
python -m pip install -r requirements-lock.txt

python -m pip check
```

### 7.4. Tạo file cấu hình

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

### 7.5. Khởi tạo cơ sở dữ liệu

```powershell
python -m database.init_db
```

Hai cơ sở dữ liệu SQLite sẽ được tạo theo cấu
hình mặc định:

- database/adapter.db
- database/finance.db

Không cần cài đặt PostgreSQL, MySQL hoặc DBeaver.

### 7.6. Kiểm tra môi trường

```powershell
python -m tests.check_environment
```

## 8. Tài liệu kỹ thuật

Các thành viên cần đọc những tài liệu sau
trước khi bắt đầu lập trình:

| Tài liệu | Nội dung |
|---|---|
| [Data Mapping](contracts/data_mapping.md) | Quy tắc ánh xạ dữ liệu |
| [Data Contract](contracts/data_contract.md) | Giao ước giữa các module |
| [API Contract](contracts/api_contract.md) | Giao ước HTTP API |

Các module dùng chung:

- shared/schemas.py
- shared/contracts.py
- shared/errors.py
- shared/config.py

Dữ liệu kiểm thử:

- samples/input/: Thông điệp đầu vào.
- samples/expected/: Kết quả mong đợi.
- samples/invalid/: Dữ liệu không hợp lệ.

Không tự ý thay đổi các giao ước, mô hình dữ
liệu và cấu trúc database dùng chung.

## 9. API theo kiến trúc dự án

### Integration Adapter - Port 8000

| Method | Endpoint | Chức năng |
|---|---|---|
| GET | /health | Kiểm tra dịch vụ |
| POST | /api/messages/academic | Tiếp nhận JSON |
| POST | /api/messages/portal | Tiếp nhận XML |
| POST | /api/messages/legacy | Tiếp nhận CSV |

### Finance System - Port 8001

| Method | Endpoint | Chức năng |
|---|---|---|
| GET | /health | Kiểm tra dịch vụ |
| POST | /api/finance/transactions | Ghi nhận học phí |
| GET | /api/finance/transactions | Lấy danh sách giao dịch |

Các endpoint Adapter và Finance đã được tích hợp trên
nhánh `develop`. Adapter chuẩn hóa, xác thực, bổ sung
đơn giá từ `adapter.db`, lọc thông điệp và gửi Finance
qua HTTP. Finance lưu giao dịch trong `finance.db`.

## 10. Kiểm thử

Kiểm tra nền tảng dùng chung:

```powershell
python -m tests.check_schemas

python -m tests.check_samples

python -m tests.check_contracts

python -m tests.check_database

python -m tests.check_environment
```

Chạy toàn bộ backend tests bằng Python 3.12 trong `.venv`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Trên Windows nếu thư mục tạm mặc định bị chặn quyền, chạy
lệnh trong CMD với thư mục test chuyên dụng:

```cmd
call .venv\Scripts\activate.bat && python -m pytest -q --basetemp=D:\EIP_Test_Temp\run_%RANDOM%_%RANDOM% -p no:cacheprovider
```

Lần kiểm thử tích hợp gần nhất: 262 PASS, 0 FAIL, 0 ERROR,
0 SKIPPED và 1 cảnh báo deprecation Starlette/httpx.

### Các kịch bản kiểm thử chính

| Kịch bản | Kết quả mong đợi |
|---|---|
| JSON hợp lệ | Chuẩn hóa thành công |
| XML hợp lệ | Chuẩn hóa thành công |
| CSV hợp lệ | Chuẩn hóa thành công |
| Thiếu mã sinh viên | Từ chối thông điệp |
| Không tìm thấy đơn giá | Dừng xử lý |
| Học phí không hợp lệ | Finance từ chối |
| Giao dịch trùng lặp | Không ghi nhận hai lần |
| Finance không hoạt động | Trả về lỗi phù hợp |

Ba thông điệp mẫu hợp lệ sử dụng cùng mã đăng
ký REG001 để chứng minh kết quả chuẩn hóa tương
đương. Khi gửi cả ba, Finance chỉ ghi nhận một
giao dịch nếu nội dung giống nhau.

## 11. Quy trình Git

- main: Phiên bản ổn định.
- develop: Nhánh tích hợp chung.
- feature/normalizer: Nhánh SV1.
- feature/enricher: Nhánh SV2.
- feature/finance: Nhánh SV3.

Các thành viên chỉ lập trình trên nhánh được
phân công.

Sau khi hoàn thành chức năng:

1. Kiểm tra mã nguồn.
2. Chạy kiểm thử.
3. Commit bằng tiếng Việt.
4. Push lên nhánh cá nhân.
5. Tạo Pull Request vào develop.
6. Nhóm trưởng kiểm tra và merge.

Không push trực tiếp vào main hoặc develop
trong giai đoạn phát triển nhóm.

Không commit file .env, .venv, database SQLite
và các file cache Python.

## 12. Quy định sử dụng AI Agent
-AI Agent phải tuân thủ các quy định trong
[AGENTS.md](AGENTS.md) trước khi thực hiện
bất kỳ nhiệm vụ lập trình nào.
- Đọc README.md và các tài liệu trong contracts/.
- Kiểm tra mã nguồn trước khi lập trình.
- Lập kế hoạch trước khi chỉnh sửa file.
- Chỉ thực hiện nhiệm vụ được phân công.
- Không thay đổi giao ước kỹ thuật dùng chung.
- Không sửa mã nguồn của thành viên khác.
- Không tự động commit, push hoặc merge.
- Phải chạy kiểm thử thực tế.
- Phải giải thích được mã nguồn đã tạo.

## 13. Trạng thái dự án

Trạng thái dưới đây phản ánh nhánh `develop` sau khi
tích hợp SV1, SV2 và SV3. Backend đã có đủ Adapter,
Finance API, Repository, ba translator, Content Enricher,
Content Filter và Finance HTTP Client.

- [x] Thiết kế kiến trúc.
- [x] Khởi tạo repository.
- [x] Canonical Data Model.
- [x] Data Mapping.
- [x] Data Contract.
- [x] API Contract.
- [x] Dữ liệu mẫu.
- [x] Khởi tạo SQLite.
- [x] Nghiệm thu môi trường lập trình.
- [x] Message Translator.
- [x] Normalizer.
- [x] Data Validation.
- [x] Content Enricher.
- [x] Content Filter.
- [x] Integration Pipeline.
- [x] Adapter API.
- [x] Finance API.
- [x] Postman Collection.
- [x] Kiểm thử backend tích hợp.
- [x] Báo cáo và nghiệm thu backend.

## 14. Hướng phát triển bổ sung

Sau khi hoàn thành backend và kiểm thử tích hợp,
nhóm có thể cân nhắc:

- Frontend Integration Dashboard.
- Trực quan hóa quá trình xử lý thông điệp.
- Công bố tài liệu API bằng Postman Documenter.
- Nhật ký xử lý thông điệp.

Các chức năng mở rộng không được làm ảnh hưởng
đến việc hoàn thành yêu cầu chính của đề tài.
