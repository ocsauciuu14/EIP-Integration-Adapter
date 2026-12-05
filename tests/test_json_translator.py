import json
from pathlib import Path

import pytest

from adapter.translators.json_translator import translate_json
from shared.errors import IntegrationError


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_translate_academic_sample():
    raw_data = (
        PROJECT_ROOT / "samples" / "input" / "academic.json"
    ).read_text(encoding="utf-8")

    assert translate_json(raw_data) == {
        "registration_id": "REG001",
        "student_id": "SV001",
        "student_name": "Nguyen Van A",
        "course_id": "INT1306",
        "credits": 3,
        "semester": "2026-1",
        "email": "sv001@example.com",
    }


@pytest.mark.parametrize("raw_data", ["{", "[]", '"message"', "null"])
def test_invalid_json_or_non_object_raises_invalid_format(raw_data):
    with pytest.raises(IntegrationError) as error_info:
        translate_json(raw_data)

    assert error_info.value.code == "INVALID_FORMAT"


def test_translate_preserves_credit_type_and_missing_required_fields():
    result = translate_json(json.dumps({"credit": "3"}))

    assert result["credits"] == "3"
    assert "registration_id" not in result
    assert "student_id" not in result
    assert result["student_name"] is None
    assert result["email"] is None
