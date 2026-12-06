from pathlib import Path

import pytest

from adapter.translators.csv_translator import translate_csv
from shared.errors import IntegrationError


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_translate_legacy_sample():
    raw_data = (
        PROJECT_ROOT / "samples" / "input" / "legacy.csv"
    ).read_text(encoding="utf-8")

    assert translate_csv(raw_data) == {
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
    [
        "",
        "reg_id,msv\n",
        "reg_id,msv\nREG001,SV001\nREG002,SV002\n",
        'reg_id,msv\nREG001,"SV001\n',
        "reg_id,msv\nREG001,SV001,EXTRA\n",
        "reg_id,reg_id\nREG001,REG002\n",
    ],
)
def test_invalid_csv_structure_raises_invalid_format(raw_data):
    with pytest.raises(IntegrationError) as error_info:
        translate_csv(raw_data)

    assert error_info.value.code == "INVALID_FORMAT"


def test_missing_required_column_is_left_for_validator():
    result = translate_csv("reg_id,so_tc\nREG001,3\n")

    assert result["registration_id"] == "REG001"
    assert "student_id" not in result
    assert result["credits"] == 3


@pytest.mark.parametrize("credits", ["3", " 3 ", "+3"])
def test_integer_credit_text_is_converted(credits):
    result = translate_csv(f"so_tc\n{credits}\n")

    assert result["credits"] == 3


@pytest.mark.parametrize("credits", ["3.0", "three", ""])
def test_invalid_credit_text_is_preserved_for_validator(credits):
    result = translate_csv(f"so_tc\n{credits}\n")

    assert result["credits"] == credits


def test_5000_digit_credit_text_is_preserved_for_validator():
    oversized_integer = "9" * 5000
    result = translate_csv(
        "reg_id,so_tc\nREG001," + oversized_integer
    )

    assert result["credits"] == oversized_integer
