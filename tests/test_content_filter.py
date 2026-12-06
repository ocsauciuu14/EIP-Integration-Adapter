import json
from pathlib import Path

import pytest

from adapter.patterns.content_filter import filter_message
from shared.errors import IntegrationError
from shared.schemas import EnrichedMessage, FinanceMessage


def _load_expected(filename: str) -> dict:
    path = Path("samples/expected") / filename
    return json.loads(path.read_text(encoding="utf-8-sig"))


def test_filter_message_matches_expected_sample() -> None:
    """Kiểm tra kết quả lọc khớp 100% với samples/expected/finance.json."""
    enriched = EnrichedMessage(**_load_expected("enriched.json"))
    expected = FinanceMessage(**_load_expected("finance.json"))

    filtered = filter_message(enriched)

    assert filtered == expected


def test_filter_message_removes_personal_fields_and_preserves_values() -> None:
    """Kiểm tra loại bỏ student_name, email và giữ nguyên 8 trường Finance."""
    enriched = EnrichedMessage(**_load_expected("enriched.json"))

    filtered = filter_message(enriched)
    dumped = filtered.model_dump()

    assert "student_name" not in dumped
    assert "email" not in dumped
    assert set(dumped.keys()) == {
        "registration_id",
        "student_id",
        "course_id",
        "credits",
        "semester",
        "price_per_credit",
        "tuition_amount",
        "currency",
    }
    assert dumped["tuition_amount"] == enriched.tuition_amount


def test_filter_message_with_none_optional_fields() -> None:
    """Kiểm tra lọc thông điệp khi các trường tùy chọn vốn đã là None."""
    enriched = EnrichedMessage(
        registration_id="REG010",
        student_id="SV010",
        student_name=None,
        course_id="INT1319",
        credits=2,
        semester="2026-1",
        email=None,
        price_per_credit=450000,
        tuition_amount=900000,
        currency="VND",
    )

    filtered = filter_message(enriched)

    assert filtered.registration_id == "REG010"
    assert filtered.tuition_amount == 900000


def test_filter_message_invalid_input_raises_filter_error() -> None:
    """Kiểm tra ném IntegrationError(FILTER_ERROR) khi đầu vào không hợp lệ."""
    with pytest.raises(IntegrationError) as exc_info:
        filter_message(None)  # type: ignore[arg-type]

    err = exc_info.value
    assert err.stage == "content_filter"
    assert err.code == "FILTER_ERROR"
    assert err.finance_delivery is None
