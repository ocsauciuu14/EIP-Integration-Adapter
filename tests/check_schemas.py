from pydantic import ValidationError
from shared.schemas import CanonicalMessage


data = {
    "registration_id": "REG001",
    "student_id": "SV001",
    "student_name": "Nguyen Van A",
    "course_id": "INT1306",
    "credits": 3,
    "semester": "2026-1",
    "email": "sv001@example.com"
}


# Test 1: Du lieu hop le

message = CanonicalMessage(**data)

print("TEST 1: VALID MESSAGE")
print(message.model_dump_json(indent=4))


# Test 2: Thieu ma sinh vien

invalid_data = data.copy()
invalid_data.pop("student_id")

print("\nTEST 2: MISSING STUDENT ID")

try:
    CanonicalMessage(**invalid_data)

except ValidationError as e:
    print(e)

else:
    raise AssertionError(
        "Schema chap nhan du lieu khong hop le"
    )


# Test 3: So tin chi am

invalid_data = data.copy()
invalid_data["credits"] = -3

print("\nTEST 3: INVALID CREDITS")

try:
    CanonicalMessage(**invalid_data)

except ValidationError as e:
    print(e)
    print("PASS: Kiem tra schema")