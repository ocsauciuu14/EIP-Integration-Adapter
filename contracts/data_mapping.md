# DATA MAPPING SPECIFICATION

## 1. Mục đích

Quy định cách chuyển đổi thông điệp từ Academic System, Student Portal và Legacy System sang Canonical Data Model của Integration Adapter.

## 2. Định dạng thông điệp

| Hệ thống | Source | Định dạng | Content-Type |
|---|---|---|---|
| Academic System | academic | JSON | application/json |
| Student Portal | portal | XML | application/xml |
| Legacy System | legacy | CSV | text/csv |

## 3. Bảng ánh xạ dữ liệu

| Canonical Field | Academic JSON | Portal XML | Legacy CSV | Kiểu dữ liệu | Bắt buộc |
|---|---|---|---|---|---|
| registration_id | registrationId | id | reg_id | string | Có |
| student_id | studentId | student/code | msv | string | Có |
| student_name | studentName | student/name | ho_ten | string | Không |
| course_id | courseId | subject/code | mhp | string | Có |
| credits | credit | subject/credits | so_tc | integer | Có |
| semester | semester | term | hoc_ky | string | Có |
| email | email | student/email | email | string | Không |

Đường dẫn XML được tính tương đối từ phần tử gốc registration.

## 4. Quy tắc chuẩn hóa

- Tên trường dữ liệu chuẩn sử dụng snake_case.
- Loại bỏ khoảng trắng thừa ở đầu và cuối chuỗi.
- Chuyển số tín chỉ dạng chuỗi từ XML và CSV sang số nguyên nếu hợp lệ.
- Không tự động chuyển đổi số thực thành số nguyên hoặc chấp nhận giá trị boolean làm số tín chỉ.
- Trường bắt buộc bị thiếu không được tự gán giá trị mặc định.
- Trường tùy chọn bị thiếu được biểu diễn bằng None trong Python hoặc null trong JSON.
- Học kỳ sử dụng định dạng YYYY-S, trong đó S là 1 hoặc 2.
- Mỗi thông điệp CSV chứa một bản ghi đăng ký học phần.
- Các thông điệp mẫu sử dụng UTF-8.

## 5. Quy tắc Content Enricher

| Trường bổ sung | Nguồn dữ liệu |
|---|---|
| price_per_credit | Tra cứu đơn giá theo course_id và semester |
| tuition_amount | credits * price_per_credit |
| currency | Nguồn dữ liệu đơn giá, chỉ hỗ trợ VND |

Nếu không tìm thấy đơn giá, dừng xử lý và không gửi thông điệp sang Finance.

## 6. Quy tắc Content Filter

Chỉ cho phép các trường sau được gửi sang Finance:

- registration_id
- student_id
- course_id
- credits
- semester
- price_per_credit
- tuition_amount
- currency

Loại bỏ student_name, email và các trường ngoài danh sách được phép.

## 7. Mô hình dữ liệu dùng chung

Các mô hình được định nghĩa trong shared/schemas.py:

- CanonicalMessage
- EnrichedMessage
- FinanceMessage

## 8. Dữ liệu kiểm thử

- samples/input/: Thông điệp đầu vào hợp lệ.
- samples/expected/: Kết quả mong đợi tại từng giai đoạn.
- samples/invalid/: Thông điệp kiểm thử ngoại lệ.

Ba thông điệp đầu vào hợp lệ phải tạo ra dữ liệu Canonical tương đương nhau.

Toàn bộ dữ liệu sinh viên và đơn giá học phí đều là dữ liệu giả lập, không phải dữ liệu chính thức của PTIT.

## 9. Quy định thay đổi

Các thành viên không tự ý thay đổi tên trường, kiểu dữ liệu hoặc quy tắc ánh xạ khi chưa thống nhất với nhóm trưởng.