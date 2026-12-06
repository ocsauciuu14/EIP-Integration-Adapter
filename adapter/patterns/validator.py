from typing import Any

from pydantic import ValidationError

from shared.errors import IntegrationError
from shared.schemas import CanonicalMessage


_REQUIRED_FIELDS = (
    "registration_id",
    "student_id",
    "course_id",
    "credits",
    "semester",
)


def validate(message: dict[str, Any]) -> CanonicalMessage:
    """Validate a normalized dictionary using the shared canonical model."""
    if not isinstance(message, dict):
        raise IntegrationError(
            stage="validation",
            code="INVALID_FIELD_VALUE",
            message="Normalized message must be an object.",
        )

    missing_fields = [
        field_name
        for field_name in _REQUIRED_FIELDS
        if field_name not in message
        or message[field_name] is None
        or (
            isinstance(message[field_name], str)
            and not message[field_name].strip()
        )
    ]
    if missing_fields:
        raise IntegrationError(
            stage="validation",
            code="MISSING_REQUIRED_FIELD",
            message=(
                "Missing required field(s): "
                + ", ".join(missing_fields)
            ),
        )

    try:
        return CanonicalMessage.model_validate(message)
    except ValidationError as exc:
        raise IntegrationError(
            stage="validation",
            code="INVALID_FIELD_VALUE",
            message="One or more fields have an invalid type or value.",
        ) from exc
