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


@pytest.mark.parametrize("credits", [3.5, True])
def test_translate_does_not_coerce_non_integer_json_credit(credits):
    result = translate_json(json.dumps({"credit": credits}))

    assert type(result["credits"]) is type(credits)
    assert result["credits"] == credits


@pytest.mark.parametrize(
    ("raw_data", "expected_code"),
    [
        ('{"credit":NaN}', "INVALID_FORMAT"),
        ('{"credit":Infinity}', "INVALID_FORMAT"),
        ('{"studentName":-Infinity}', "INVALID_FORMAT"),
        ('{"metadata":{"score":NaN}}', "INVALID_FORMAT"),
        ('{"credit":1e999}', "INVALID_FIELD_VALUE"),
        ('{"studentName":1e999}', "INVALID_FIELD_VALUE"),
    ],
)
def test_non_finite_json_values_are_rejected(raw_data, expected_code):
    with pytest.raises(IntegrationError) as error_info:
        translate_json(raw_data)

    assert error_info.value.code == expected_code


def test_translate_valid_json_with_finite_numbers():
    result = translate_json(
        '{"registrationId":"REG001","credit":3,'
        '"studentName":"Student"}'
    )

    assert result["registration_id"] == "REG001"
    assert result["credits"] == 3
    assert result["student_name"] == "Student"


@pytest.mark.parametrize("escaped_surrogate", [r"\ud800", r"\udfff"])
@pytest.mark.parametrize("field", ["studentName", "studentId"])
def test_translate_rejects_lone_unicode_surrogates(escaped_surrogate, field):
    raw_data = '{"' + field + '":"' + escaped_surrogate + '"}'

    with pytest.raises(IntegrationError) as error_info:
        translate_json(raw_data)

    assert error_info.value.code == "INVALID_FIELD_VALUE"


def test_translate_preserves_valid_unicode_text():
    result = translate_json(
        '{"studentName":"Nguyễn An 😊","studentId":"SV-東京"}'
    )

    assert result["student_name"] == "Nguyễn An 😊"
    assert result["student_id"] == "SV-東京"


def test_translate_rejects_lone_surrogate_in_nested_or_key_text():
    for raw_data in (r'{"metadata":{"label":"\ud800"}}', r'{"\udfff":1}'):
        with pytest.raises(IntegrationError) as error_info:
            translate_json(raw_data)

        assert error_info.value.code == "INVALID_FIELD_VALUE"


def test_translate_rejects_integer_beyond_python_conversion_limit():
    oversized_integer = "9" * 5000

    with pytest.raises(IntegrationError) as error_info:
        translate_json('{"credit":' + oversized_integer + '}')

    assert error_info.value.code == "INVALID_FIELD_VALUE"
