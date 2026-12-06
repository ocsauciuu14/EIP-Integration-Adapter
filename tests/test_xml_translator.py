from pathlib import Path

import pytest

from adapter.translators.xml_translator import translate_xml
from shared.errors import IntegrationError


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_translate_portal_sample():
    raw_data = (
        PROJECT_ROOT / "samples" / "input" / "portal.xml"
    ).read_text(encoding="utf-8")

    assert translate_xml(raw_data) == {
        "registration_id": "REG001",
        "student_id": "SV001",
        "student_name": "Nguyen Van A",
        "course_id": "INT1306",
        "credits": 3,
        "semester": "2026-1",
        "email": "sv001@example.com",
    }


@pytest.mark.parametrize(
    "raw_data",
    ["<registration>", "<other />", "<!DOCTYPE x [<!ENTITY a 'b'>]><registration>&a;</registration>"],
)
def test_invalid_xml_or_root_raises_invalid_format(raw_data):
    with pytest.raises(IntegrationError) as error_info:
        translate_xml(raw_data)

    assert error_info.value.code == "INVALID_FORMAT"


def test_missing_fields_are_left_for_validator():
    result = translate_xml("<registration><student><name>Student</name></student></registration>")

    assert "registration_id" not in result
    assert "student_id" not in result
    assert result["student_name"] == "Student"
    assert result["email"] is None


@pytest.mark.parametrize("credits", ["3", " 3 ", "+3"])
def test_integer_credit_text_is_converted(credits):
    result = translate_xml(
        f"<registration><subject><credits>{credits}</credits></subject></registration>"
    )

    assert result["credits"] == 3


@pytest.mark.parametrize("credits", ["3.0", "three", ""])
def test_invalid_credit_text_is_preserved_for_validator(credits):
    result = translate_xml(
        f"<registration><subject><credits>{credits}</credits></subject></registration>"
    )

    assert result["credits"] == credits


def test_5000_digit_credit_text_is_preserved_for_validator():
    oversized_integer = "9" * 5000
    result = translate_xml(
        "<registration><subject><credits>"
        + oversized_integer
        + "</credits></subject></registration>"
    )

    assert result["credits"] == oversized_integer
