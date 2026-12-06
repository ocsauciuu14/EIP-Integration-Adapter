import json
import math
from typing import Any

from shared.errors import IntegrationError


_FIELD_MAPPING = {
    "registrationId": "registration_id",
    "studentId": "student_id",
    "studentName": "student_name",
    "courseId": "course_id",
    "credit": "credits",
    "semester": "semester",
    "email": "email",
}


def _reject_non_json_constant(value: str) -> None:
    raise IntegrationError(
        stage="translator",
        code="INVALID_FORMAT",
        message=f"Academic JSON contains non-standard constant: {value}.",
    )


def _parse_finite_float(value: str) -> float:
    parsed_value = float(value)
    if not math.isfinite(parsed_value):
        raise IntegrationError(
            stage="translator",
            code="INVALID_FIELD_VALUE",
            message="Academic JSON contains a number outside the supported range.",
        )
    return parsed_value


def _parse_integer(value: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise IntegrationError(
            stage="translator",
            code="INVALID_FIELD_VALUE",
            message="Academic JSON contains an integer that cannot be represented.",
        ) from exc


def _validate_unicode(value: Any) -> None:
    """Reject strings containing lone surrogate code points."""
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise IntegrationError(
                stage="translator",
                code="INVALID_FIELD_VALUE",
                message="Academic JSON contains invalid Unicode text.",
            ) from exc
    elif isinstance(value, dict):
        for key, item in value.items():
            _validate_unicode(key)
            _validate_unicode(item)
    elif isinstance(value, list):
        for item in value:
            _validate_unicode(item)


def translate_json(raw_data: str) -> dict[str, Any]:
    """Parse one Academic JSON object and map it to canonical field names."""
    try:
        source_message = json.loads(
            raw_data,
            parse_constant=_reject_non_json_constant,
            parse_float=_parse_finite_float,
            parse_int=_parse_integer,
        )
    except (json.JSONDecodeError, TypeError) as exc:
        raise IntegrationError(
            stage="translator",
            code="INVALID_FORMAT",
            message="Academic message is not valid JSON.",
        ) from exc

    if not isinstance(source_message, dict):
        raise IntegrationError(
            stage="translator",
            code="INVALID_FORMAT",
            message="Academic JSON message must be an object.",
        )

    _validate_unicode(source_message)

    translated = {
        canonical_name: source_message[source_name]
        for source_name, canonical_name in _FIELD_MAPPING.items()
        if source_name in source_message
    }

    for optional_field in ("student_name", "email"):
        translated.setdefault(optional_field, None)

    return translated
