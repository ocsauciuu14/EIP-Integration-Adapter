import json
from pathlib import Path

import pytest

from adapter.patterns.validator import validate
from shared.errors import IntegrationError
from shared.schemas import CanonicalMessage


PROJECT_ROOT = Path(__file__).resolve().parents[1]
VALID_MESSAGE = json.loads(
    (PROJECT_ROOT / "samples" / "expected" / "canonical.json").read_text(
        encoding="utf-8"
    )
)


def test_validate_returns_shared_canonical_message():
    result = validate(VALID_MESSAGE)

    assert isinstance(result, CanonicalMessage)
    assert result.model_dump() == VALID_MESSAGE


@pytest.mark.parametrize(
    "field_name",
    ["registration_id", "student_id", "course_id", "credits", "semester"],
)
@pytest.mark.parametrize("case", ["missing", "null", "empty"])
def test_missing_null_or_empty_required_field_raises_missing_required(
    field_name, case
):
    message = VALID_MESSAGE.copy()
    if case == "missing":
        message.pop(field_name)
    elif case == "null":
        message[field_name] = None
    else:
        message[field_name] = "  "

    with pytest.raises(IntegrationError) as error_info:
        validate(message)

    assert error_info.value.code == "MISSING_REQUIRED_FIELD"


@pytest.mark.parametrize(
    "invalid_credits",
    [-1, True, 3.0, "3", "invalid"],
)
def test_invalid_credit_type_or_value_raises_invalid_field_value(invalid_credits):
    message = {**VALID_MESSAGE, "credits": invalid_credits}

    with pytest.raises(IntegrationError) as error_info:
        validate(message)

    assert error_info.value.code == "INVALID_FIELD_VALUE"


@pytest.mark.parametrize("semester", ["2026", "2026-3", "bad"])
def test_invalid_semester_raises_invalid_field_value(semester):
    message = {**VALID_MESSAGE, "semester": semester}

    with pytest.raises(IntegrationError) as error_info:
        validate(message)

    assert error_info.value.code == "INVALID_FIELD_VALUE"


def test_unexpected_field_raises_invalid_field_value():
    message = {**VALID_MESSAGE, "unknown": "value"}

    with pytest.raises(IntegrationError) as error_info:
        validate(message)

    assert error_info.value.code == "INVALID_FIELD_VALUE"


def test_required_zero_credit_is_invalid_not_missing():
    message = {**VALID_MESSAGE, "credits": 0}

    with pytest.raises(IntegrationError) as error_info:
        validate(message)

    assert error_info.value.code == "INVALID_FIELD_VALUE"


def test_pydantic_model_is_not_redefined():
    assert CanonicalMessage.__module__ == "shared.schemas"
