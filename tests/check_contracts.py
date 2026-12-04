from shared.errors import IntegrationError

from shared.contracts import (
    TuitionRate,
    TuitionRateRepository
)


# Kiem tra Exception dung chung

try:
    raise IntegrationError(
        stage="content_enricher",
        code="RATE_NOT_FOUND",
        message="Khong tim thay don gia"
    )

except IntegrationError as e:

    result = e.to_dict()

    assert result["status"] == "failed"

    assert result["failed_stage"] == (
        "content_enricher"
    )

    assert result["error_code"] == (
        "RATE_NOT_FOUND"
    )

    print("PASS: IntegrationError")


# Tao repository gia lap

class FakeRepository:

    def find_rate(
        self,
        course_id: str,
        semester: str
    ) -> TuitionRate | None:

        if (
            course_id == "INT1306"
            and semester == "2026-1"
        ):
            return {
                "price_per_credit": 500000,
                "currency": "VND"
            }

        return None


repository: TuitionRateRepository = FakeRepository()


# Kiem tra tra cuu thanh cong

rate = repository.find_rate(
    "INT1306",
    "2026-1"
)

assert rate == {
    "price_per_credit": 500000,
    "currency": "VND"
}

print("PASS: Tim thay don gia")


# Kiem tra tra cuu that bai

rate = repository.find_rate(
    "UNKNOWN",
    "2026-1"
)

assert rate is None

print("PASS: Khong tim thay don gia")

# Kiem tra trang thai chuyen tiep Finance

error = IntegrationError(
    stage="validation",
    code="MISSING_REQUIRED_FIELD",
    message="Missing student_id"
)

assert error.finance_delivery is None


test_cases = [
    ("FINANCE_UNAVAILABLE", "not_sent"),
    ("FINANCE_REJECTED", "rejected"),
    ("FINANCE_TIMEOUT", "unknown")
]


for error_code, delivery in test_cases:

    error = IntegrationError(
        stage="finance",
        code=error_code,
        message="Finance error",
        finance_delivery=delivery
    )

    assert error.finance_delivery == delivery

    assert error.to_dict() == {
        "status": "failed",
        "failed_stage": "finance",
        "error_code": error_code,
        "message": "Finance error"
    }


print("PASS: Finance delivery metadata")