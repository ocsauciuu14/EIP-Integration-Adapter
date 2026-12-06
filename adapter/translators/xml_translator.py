import re
from typing import Any

from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from shared.errors import IntegrationError


_FIELD_PATHS = {
    "registration_id": "id",
    "student_id": "student/code",
    "student_name": "student/name",
    "course_id": "subject/code",
    "credits": "subject/credits",
    "semester": "term",
    "email": "student/email",
}
_INTEGER_TEXT = re.compile(r"[+-]?\d+")


def translate_xml(raw_data: str) -> dict[str, Any]:
    """Parse one Portal registration XML document into canonical fields."""
    try:
        root = ElementTree.fromstring(raw_data)
    except (ElementTree.ParseError, DefusedXmlException, TypeError) as exc:
        raise IntegrationError(
            stage="translator",
            code="INVALID_FORMAT",
            message="Portal message is not valid XML.",
        ) from exc

    if root.tag != "registration":
        raise IntegrationError(
            stage="translator",
            code="INVALID_FORMAT",
            message="Portal XML root element must be registration.",
        )

    translated: dict[str, Any] = {}
    for canonical_name, path in _FIELD_PATHS.items():
        element = root.find(path)
        if element is None:
            continue

        value = element.text if element.text is not None else ""
        if canonical_name == "credits":
            stripped_value = value.strip()
            if _INTEGER_TEXT.fullmatch(stripped_value):
                try:
                    value = int(stripped_value)
                except ValueError:
                    # Preserve the source value so Validator reports it.
                    pass

        translated[canonical_name] = value

    for optional_field in ("student_name", "email"):
        translated.setdefault(optional_field, None)

    return translated
