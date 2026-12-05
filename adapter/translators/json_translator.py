import json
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


def translate_json(raw_data: str) -> dict[str, Any]:
    """Parse one Academic JSON object and map it to canonical field names."""
    try:
        source_message = json.loads(raw_data)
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

    translated = {
        canonical_name: source_message[source_name]
        for source_name, canonical_name in _FIELD_MAPPING.items()
        if source_name in source_message
    }

    for optional_field in ("student_name", "email"):
        translated.setdefault(optional_field, None)

    return translated
