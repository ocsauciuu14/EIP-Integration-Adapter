# AGENTS.md

## 1. Vai trò của AI Agent

Bạn là AI Coding Agent hỗ trợ phát triển dự án
EIP-Integration-Adapter.

Đây là bài tập lớn môn Nhập môn tích hợp hệ thống,
chủ đề 11: Chuẩn hóa và chuyển đổi thông điệp bằng
Enterprise Integration Patterns.

Dự án được phát triển bởi ba thành viên, mỗi thành
viên có phạm vi công việc và trách nhiệm riêng.

Mục tiêu của Agent là hỗ trợ lập trình, phân tích,
kiểm thử và giải thích mã nguồn.

Không tự ý hoàn thành công việc ngoài phạm vi
được người dùng giao.

## 2. Công nghệ bắt buộc

- Python 3.12.
- FastAPI.
- SQLite.
- Pydantic.
- HTTPX.
- Uvicorn.
- Pytest.
- python-dotenv.
- defusedxml.

Ưu tiên sử dụng thư viện chuẩn của Python khi
có thể, bao gồm:

- sqlite3.
- json.
- csv.
- pathlib.
- logging.
- contextlib.

Không tự ý bổ sung framework, thư viện hoặc
công nghệ mới khi chưa được phê duyệt.

Không chuyển đổi sang PostgreSQL, MySQL, MongoDB
hoặc cơ sở dữ liệu khác.

## 3. Tài liệu bắt buộc phải đọc

Trước khi thực hiện bất kỳ nhiệm vụ lập trình nào,
Agent phải đọc:

1. README.md.
2. contracts/data_mapping.md.
3. contracts/data_contract.md.
4. contracts/api_contract.md.
5. shared/schemas.py.
6. shared/contracts.py.
7. shared/errors.py.
8. shared/config.py.

Kiểm tra thêm các thư mục liên quan:

- database/.
- samples/input/.
- samples/expected/.
- samples/invalid/.
- tests/.

Đọc requirements.txt và requirements-lock.txt
để xác định môi trường lập trình hiện tại.

Không suy đoán chữ ký hàm hoặc cấu trúc dữ liệu
nếu đã có giao ước kỹ thuật tương ứng.

## 4. Kiến trúc hệ thống

Hệ thống bao gồm:

- Academic System: gửi JSON.
- Student Portal: gửi XML.
- Legacy System: gửi CSV.
- Integration Adapter.
- Finance System.

Integration Adapter xử lý thông điệp theo thứ tự:

1. Message Translator và Normalizer.
2. Data Validation.
3. Content Enricher.
4. Content Filter.
5. Finance Client.

Integration Adapter và Finance System phải chạy
trong hai tiến trình độc lập.

Adapter gửi thông điệp sang Finance thông qua
HTTP API.

Adapter không được gọi trực tiếp các hàm nghiệp
vụ hoặc repository nội bộ của Finance.

Adapter không được ghi trực tiếp vào finance.db.

## 5. Phân chia phạm vi công việc

### 5.1. SV1 - Nhóm trưởng

Nhánh: feature/normalizer.

Phạm vi lập trình chính:

- adapter/main.py
- adapter/pipeline.py
- adapter/translators/
- adapter/patterns/normalizer.py
- adapter/patterns/validator.py
- tests/test_json_translator.py
- tests/test_xml_translator.py
- tests/test_csv_translator.py
- tests/test_normalizer.py
- tests/test_validator.py
- tests/test_pipeline.py
- tests/test_adapter_api.py
- docs/SV1_System_Integration.md

Trách nhiệm:

- Chuẩn hóa thông điệp.
- Kiểm tra dữ liệu.
- Điều phối Integration Pipeline.
- Xây dựng Adapter API.
- Tích hợp các module.
- Kiểm thử toàn hệ thống.

Việc chỉnh sửa nền tảng chung phải được nhóm
trưởng phê duyệt rõ ràng.

### 5.2. SV2 - Data Integration

Nhánh: feature/enricher.

Phạm vi lập trình chính:

- adapter/services/tuition_repository.py
- adapter/patterns/content_enricher.py
- adapter/patterns/content_filter.py
- tests/test_tuition_repository.py
- tests/test_content_enricher.py
- tests/test_content_filter.py
- docs/SV2_Data_Integration.md

Trách nhiệm:

- Truy vấn đơn giá tín chỉ từ SQLite.
- Xây dựng Content Enricher.
- Tính toán học phí.
- Xây dựng Content Filter.
- Xử lý ngoại lệ truy vấn dữ liệu.
- Kiểm thử các module phụ trách.

Không triển khai Normalizer, Adapter API hoặc
Finance API.

### 5.3. SV3 - Application Integration

Nhánh: feature/finance.

Phạm vi lập trình chính:

- sources/academic.py
- sources/portal.py
- sources/legacy.py
- finance/main.py
- finance/repository.py
- adapter/services/finance_client.py
- tests/test_finance.py
- tests/test_finance_client.py
- postman/
- docs/SV3_Application_Integration.md
- docs/RUN_GUIDE.md

Trách nhiệm:

- Xây dựng ba chương trình gửi thông điệp.
- Xây dựng Finance Repository.
- Xây dựng Finance API.
- Xây dựng Finance HTTP Client.
- Xử lý giao dịch trùng lặp.
- Xây dựng Postman Collection.
- Kiểm thử giao tiếp HTTP.

Không triển khai Normalizer, Content Enricher
hoặc Content Filter.

### 5.4. Quy định phạm vi

Các danh sách trên mô tả phạm vi mặc định
của từng thành viên.

Agent chỉ được tạo hoặc chỉnh sửa các file
phù hợp với nhiệm vụ hiện tại.

Nếu cần tạo thêm file hoặc chỉnh sửa ngoài
phạm vi, phải giải thích lý do và xin phê duyệt.

Không tự ý thay đổi mã nguồn thuộc trách nhiệm
của thành viên khác.

## 6. Các thành phần dùng chung

Các file và thư mục sau được xem là nền tảng
dùng chung của toàn bộ dự án:

- shared/schemas.py
- shared/contracts.py
- shared/errors.py
- shared/config.py
- contracts/
- database/
- samples/
- requirements.txt
- requirements-lock.txt
- .env.example
- README.md
- AGENTS.md

Không tự ý thay đổi những thành phần này.

Nếu phát hiện lỗi, thiếu sót hoặc mâu thuẫn:

1. Chỉ rõ file và nội dung liên quan.
2. Giải thích nguyên nhân.
3. Đánh giá ảnh hưởng đến các thành viên.
4. Đề xuất phương án xử lý.
5. Chờ nhóm trưởng phê duyệt.

Không tự chọn một giao ước khác để thuận tiện
cho việc triển khai module hiện tại.

## 7. Quy định xử lý dữ liệu

- Tuân thủ Canonical Data Model.
- Tuân thủ Data Mapping.
- Tuân thủ Data Contract.
- Tuân thủ API Contract.
- Sử dụng các Pydantic Model đã được định nghĩa.
- Không tự đổi tên trường dữ liệu.
- Không tự đổi kiểu dữ liệu.
- Không tự đổi chữ ký hàm đã thống nhất.
- Không gán giá trị mặc định cho trường bắt buộc
  khi thông điệp thiếu dữ liệu.
- Không thay đổi dữ liệu gốc ngoài các phép biến
  đổi được quy định.
- Không sử dụng dữ liệu cá nhân thật.

Content Enricher phải tính học phí theo công thức:

tuition_amount = credits * price_per_credit

Content Filter chỉ giữ lại những trường được
định nghĩa trong FinanceMessage.

Không làm sai lệch giá trị dữ liệu trong quá
trình lọc thông điệp.

## 8. Quy định sử dụng SQLite

Hệ thống sử dụng hai database độc lập:

- adapter.db: lưu đơn giá tín chỉ.
- finance.db: lưu giao dịch học phí.

Đường dẫn database phải lấy từ shared/config.py.

Yêu cầu:

- Sử dụng sqlite3.
- Sử dụng truy vấn SQL có tham số.
- Quản lý kết nối đúng cách.
- Đóng kết nối sau khi sử dụng.
- Quản lý transaction khi ghi dữ liệu.
- Phân biệt lỗi database với trường hợp không
  tìm thấy bản ghi.
- Không tự ý sửa schema database.
- Không tự ý xóa database hoặc dữ liệu hiện tại.

Không sử dụng đường dẫn tuyệt đối phụ thuộc
vào máy tính của một thành viên.

## 9. Quy định giao tiếp HTTP

Sử dụng HTTPX để gửi thông điệp giữa các
thành phần.

Địa chỉ dịch vụ và timeout phải lấy từ
shared/config.py.

Adapter mặc định chạy tại port 8000.

Finance mặc định chạy tại port 8001.

Tuân thủ HTTP Method, Content-Type, Request,
Response và HTTP Status Code trong API Contract.

Không thay thế giao tiếp HTTP thực tế bằng
việc gọi trực tiếp hàm nội bộ của Finance.

Không tự động retry request nếu chưa có
giao ước cho phép.

## 10. Quy định xử lý ngoại lệ

Sử dụng IntegrationError và các mã lỗi đã được
quy định trong Data Contract và API Contract.

Không bỏ qua ngoại lệ để tiếp tục xử lý
thông điệp không hợp lệ.

Pipeline phải dừng tại giai đoạn xảy ra lỗi.

Phân biệt rõ:

- Lỗi định dạng thông điệp.
- Lỗi dữ liệu bắt buộc.
- Lỗi giá trị không hợp lệ.
- Không tìm thấy đơn giá.
- Lỗi database.
- Lỗi kết nối Finance.
- Lỗi timeout.
- Xung đột giao dịch.

Không khẳng định Finance chưa ghi nhận giao dịch
nếu kết quả thực tế chưa xác định được do timeout
hoặc mất phản hồi.

Nếu giao ước truyền lỗi chưa đầy đủ, phải báo
lại nhóm trưởng trước khi tự thay đổi.

## 11. Tiêu chuẩn lập trình

- Ưu tiên code đơn giản, dễ đọc và dễ giải thích.
- Đặt tên biến, hàm, class và file bằng tiếng Anh.
- Sử dụng snake_case cho biến và hàm.
- Sử dụng PascalCase cho class.
- Sử dụng type hint khi phù hợp.
- Mỗi module có trách nhiệm rõ ràng.
- Hạn chế code trùng lặp.
- Không tạo abstraction không cần thiết.
- Không tạo file hoặc chức năng ngoài yêu cầu.
- Không hardcode đường dẫn, port hoặc thông tin
  đã được cung cấp trong cấu hình chung.

Comment và tài liệu giải thích có thể sử dụng
tiếng Việt.

Mọi báo cáo và nội dung trao đổi với người dùng
sử dụng tiếng Việt.

## 12. Quy định kiểm thử

Mỗi chức năng mới phải có kiểm thử phù hợp.

Kiểm tra cả trường hợp thành công và thất bại.

Ưu tiên sử dụng Pytest cho các module nghiệp vụ.

Sử dụng dữ liệu trong samples/ để đối chiếu
kết quả mong đợi.

Không chỉnh sửa dữ liệu mẫu hoặc kết quả mong
đợi chỉ để làm cho kiểm thử vượt qua.

Sử dụng database thử nghiệm riêng khi kiểm thử
các thao tác ghi dữ liệu.

Không gây ảnh hưởng đến database phát triển.

Phân biệt kiểm thử đơn vị, kiểm thử giả lập
và kiểm thử tích hợp HTTP thực tế.

Không tuyên bố đã kiểm thử thành công nếu
chưa thực sự chạy kiểm thử.

Các trạng thái nghiệm thu:

- PASS: Đã kiểm thử và đạt yêu cầu.
- FAIL: Đã kiểm thử nhưng chưa đạt.
- NOT TESTED: Chưa thể kiểm thử.

## 13. Quy định Git

Trước khi thực hiện nhiệm vụ, kiểm tra:

- Thư mục làm việc hiện tại.
- Nhánh Git hiện tại.
- git status.
- Các thay đổi chưa commit.

Không ghi đè hoặc hoàn tác thay đổi của
người dùng.

Không tự ý thực hiện:

- git commit
- git push
- git merge
- git rebase
- git reset
- git clean
- git switch
- git checkout

Chỉ thực hiện các thao tác thay đổi Git khi
người dùng yêu cầu và cho phép rõ ràng.

Nếu được yêu cầu đề xuất nội dung commit,
phải sử dụng tiếng Việt.

Không commit:

- .env
- .venv/
- Các file SQLite database.
- __pycache__/
- Các file .pyc.
- Các file cache kiểm thử.

## 14. Quy trình thực hiện nhiệm vụ

### Giai đoạn 1 - Phân tích

- Đọc tài liệu kỹ thuật.
- Kiểm tra mã nguồn hiện tại.
- Xác định nhánh và phạm vi nhiệm vụ.
- Xác định những thành phần có thể tái sử dụng.
- Phát hiện các mâu thuẫn nếu có.

### Giai đoạn 2 - Lập kế hoạch

- Chia nhiệm vụ thành các TASK cụ thể.
- Liệt kê các file cần tạo hoặc chỉnh sửa.
- Mô tả chức năng cần triển khai.
- Đề xuất các trường hợp kiểm thử.
- Chờ người dùng phê duyệt kế hoạch.

### Giai đoạn 3 - Triển khai

- Chỉ thực hiện TASK đã được phê duyệt.
- Tuân thủ phạm vi chỉnh sửa.
- Tuân thủ các giao ước kỹ thuật.
- Không tự động chuyển sang TASK tiếp theo.

### Giai đoạn 4 - Kiểm thử

- Chạy kiểm thử liên quan.
- Đối chiếu kết quả thực tế.
- Phát hiện và sửa lỗi trong phạm vi được giao.
- Báo cáo rõ những trường hợp chưa kiểm thử.

### Giai đoạn 5 - Báo cáo

Sau mỗi TASK, trình bày:

1. Mục tiêu nhiệm vụ.
2. Các file đã tạo hoặc chỉnh sửa.
3. Chức năng đã triển khai.
4. Giải thích luồng hoạt động.
5. Các lệnh kiểm thử đã chạy.
6. Kết quả kiểm thử thực tế.
7. Lỗi và hạn chế còn tồn tại.
8. Các thay đổi ngoài kế hoạch nếu có.
9. Mức độ tuân thủ giao ước kỹ thuật.

Dừng lại để người dùng nghiệm thu.

## 15. Kiểm tra nền tảng dùng chung

Khi cần kiểm tra môi trường và nền tảng,
sử dụng các lệnh:

```powershell
python -m pip check
python -m tests.check_schemas
python -m tests.check_samples
python -m tests.check_contracts
python -m tests.check_database
python -m tests.check_environment
```

Nếu database chưa được khởi tạo, sử dụng:

```powershell
python -m database.init_db
```

Khi các test nghiệp vụ đã tồn tại:

```powershell
python -m pytest -q
```

Không thay đổi điều kiện kiểm thử chỉ để
chương trình báo PASS.

## 16. Giới hạn phạm vi dự án

Trọng tâm của dự án là:

- Normalizer.
- Content Enricher.
- Content Filter.
- Canonical Data Model.
- Data Validation.
- Tích hợp hệ thống thông qua HTTP.

Không tự ý xây dựng:

- Hệ thống đăng nhập.
- Hệ thống phân quyền.
- Quản lý sinh viên hoàn chỉnh.
- Quản lý học phần hoàn chỉnh.
- Thanh toán trực tuyến.
- Docker hoặc Kubernetes.
- Message Broker.
- Frontend Dashboard.

Frontend, nhật ký xử lý và tài liệu API công
khai là các hướng mở rộng, chỉ triển khai khi
nhóm trưởng giao nhiệm vụ cụ thể.

## 17. Nguyên tắc cuối cùng

Ưu tiên tính chính xác, khả năng tích hợp,
khả năng kiểm thử và khả năng giải thích.

Không đánh đổi tính nhất quán của toàn bộ
dự án để đơn giản hóa một module riêng lẻ.

Người dùng và các thành viên phải hiểu được
mã nguồn do AI hỗ trợ xây dựng.

Khi chưa có đủ thông tin, báo cáo thiếu sót
thay vì tự ý thay đổi thiết kế.