import json
from pathlib import Path

import pytest

from adapter.patterns.content_enricher import enrich
from adapter.services.tuition_repository import SqliteTuitionRateRepository
from shared.contracts import TuitionRate
from shared.errors import IntegrationError
from shared.schemas import CanonicalMessage, EnrichedMessage


def _load_expected(filename: str) -> dict:
    path = Path("samples/expected") / filename
    return json.loads(path.read_text(encoding="utf-8-sig"))


class FakeRateRepository:
    """Repository giả lập phục vụ kiểm thử đơn vị độc lập."""

    def __init__(self, rate: TuitionRate | None = None, error: Exception | None = None) -> None:
        self.rate = rate
        self.error = error

    def find_rate(self, course_id: str, semester: str) -> TuitionRate | None:
        if self.error is not None:
            raise self.error
        return self.rate


def test_enrich_matches_expected_sample(adapter_db_path: Path) -> None:
    """Kiểm tra kết quả làm giàu khớp 100% với samples/expected/enriched.json."""
    canonical = CanonicalMessage(**_load_expected("canonical.json"))
    expected = EnrichedMessage(**_load_expected("enriched.json"))
    repo = SqliteTuitionRateRepository(db_path=adapter_db_path)

    enriched = enrich(canonical, repo)

    assert enriched == expected
    assert enriched.tuition_amount == canonical.credits * enriched.price_per_credit
    assert enriched.currency == "VND"


def test_enrich_preserves_original_fields_and_calculates_tuition() -> None:
    """Kiểm tra công thức học phí và giữ nguyên dữ liệu gốc của sinh viên."""
    canonical = CanonicalMessage(
        registration_id="REG002",
        student_id="SV002",
        student_name="Tran Thi B",
        course_id="INT1306",
        credits=4,
        semester="2026-2",
        email="sv002@example.com",
    )
    repo = FakeRateRepository(rate={"price_per_credit": 520000, "currency": "VND"})

    enriched = enrich(canonical, repo)

    assert enriched.registration_id == "REG002"
    assert enriched.student_id == "SV002"
    assert enriched.student_name == "Tran Thi B"
    assert enriched.email == "sv002@example.com"
    assert enriched.credits == 4
    assert enriched.price_per_credit == 520000
    assert enriched.tuition_amount == 2080000
    assert enriched.currency == "VND"


def test_enrich_rate_not_found_raises_integration_error() -> None:
    """Kiểm tra ném RATE_NOT_FOUND khi không tìm thấy đơn giá."""
    canonical = CanonicalMessage(**_load_expected("canonical.json"))
    repo = FakeRateRepository(rate=None)

    with pytest.raises(IntegrationError) as exc_info:
        enrich(canonical, repo)

    err = exc_info.value
    assert err.stage == "content_enricher"
    assert err.code == "RATE_NOT_FOUND"
    assert err.finance_delivery is None


def test_enrich_propagates_database_error(tmp_path: Path) -> None:
    """Kiểm tra lan truyền lỗi DATABASE_ERROR khi repository gặp sự cố SQLite."""
    canonical = CanonicalMessage(**_load_expected("canonical.json"))
    repo = SqliteTuitionRateRepository(db_path=tmp_path / "not_found.db")

    with pytest.raises(IntegrationError) as exc_info:
        enrich(canonical, repo)

    err = exc_info.value
    assert err.stage == "content_enricher"
    assert err.code == "DATABASE_ERROR"


def test_enrich_invalid_rate_payload_raises_database_error() -> None:
    """Kiểm tra xử lý dữ liệu đơn giá sai định dạng từ repository."""
    canonical = CanonicalMessage(**_load_expected("canonical.json"))
    invalid_rate: TuitionRate = {"price_per_credit": -500, "currency": "VND"}
    repo = FakeRateRepository(rate=invalid_rate)

    with pytest.raises(IntegrationError) as exc_info:
        enrich(canonical, repo)

    err = exc_info.value
    assert err.stage == "content_enricher"
    assert err.code == "DATABASE_ERROR"


@pytest.mark.parametrize(
    "invalid_rate",
    [
        {},
        {"price_per_credit": 500000},
        {"currency": "VND"},
        {"price_per_credit": None, "currency": "VND"},
        {"price_per_credit": True, "currency": "VND"},
        {"price_per_credit": 500000.0, "currency": "VND"},
        {"price_per_credit": "500000", "currency": "VND"},
        {"price_per_credit": 0, "currency": "VND"},
        {"price_per_credit": -1, "currency": "VND"},
        {"price_per_credit": 500000, "currency": "USD"},
        {"price_per_credit": 500000, "currency": None},
    ],
)
def test_enrich_rejects_invalid_repository_rates(invalid_rate: dict) -> None:
    canonical = CanonicalMessage(**_load_expected("canonical.json"))
    original = canonical.model_copy(deep=True)
    repository = FakeRateRepository(rate=invalid_rate)  # type: ignore[arg-type]

    with pytest.raises(IntegrationError) as exc_info:
        enrich(canonical, repository)

    assert exc_info.value.stage == "content_enricher"
    assert exc_info.value.code == "DATABASE_ERROR"
    assert "500000" not in exc_info.value.message
    assert canonical == original
