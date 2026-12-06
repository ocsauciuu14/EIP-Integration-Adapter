import csv
import io
import re
from typing import Any

from shared.errors import IntegrationError


_FIELD_MAPPING = {
    "reg_id": "registration_id",
    "msv": "student_id",
    "ho_ten": "student_name",
    "mhp": "course_id",
    "so_tc": "credits",
    "hoc_ky": "semester",
    "email": "email",
}
_INTEGER_TEXT = re.compile(r"[+-]?\d+")


def translate_csv(raw_data: str) -> dict[str, Any]:
    """Parse one Legacy CSV record and map its columns to canonical fields."""
    try:
        reader = csv.reader(io.StringIO(raw_data), strict=True)
        headers = next(reader, None)
        values = next(reader, None)
        extra_record = next(reader, None)
    except (csv.Error, TypeError) as exc:
        raise IntegrationError(
            stage="translator",
            code="INVALID_FORMAT",
            message="Legacy message is not valid CSV.",
        ) from exc

    if values == [] and headers is not None and len(headers) == 1:
        values = [""]

    if (
        not headers
        or any(not header.strip() for header in headers)
        or len(headers) != len(set(headers))
        or values is None
        or not values
        or extra_record is not None
        or len(values) > len(headers)
    ):
        raise IntegrationError(
            stage="translator",
            code="INVALID_FORMAT",
            message="Legacy CSV must contain a header and exactly one record.",
        )

    source_record = dict(zip(headers, values))
    translated: dict[str, Any] = {
        canonical_name: source_record[source_name]
        for source_name, canonical_name in _FIELD_MAPPING.items()
        if source_name in source_record
    }

    credit_text = translated.get("credits")
    if isinstance(credit_text, str):
        stripped_credit = credit_text.strip()
        if _INTEGER_TEXT.fullmatch(stripped_credit):
            try:
                translated["credits"] = int(stripped_credit)
            except ValueError:
                # Preserve the source value so Validator reports it.
                pass

    for optional_field in ("student_name", "email"):
        translated.setdefault(optional_field, None)

    return translated
