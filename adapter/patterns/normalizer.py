from typing import Any, Callable

from adapter.translators.csv_translator import translate_csv
from adapter.translators.json_translator import translate_json
from adapter.translators.xml_translator import translate_xml
from shared.errors import IntegrationError


_TRANSLATORS: dict[str, Callable[[str], dict[str, Any]]] = {
    "academic": translate_json,
    "portal": translate_xml,
    "legacy": translate_csv,
}


def normalize(source: str, raw_data: str) -> dict[str, Any]:
    """Translate a source message and trim surrounding string whitespace."""
    translator = _TRANSLATORS.get(source)
    if translator is None:
        raise IntegrationError(
            stage="normalizer",
            code="UNSUPPORTED_SOURCE",
            message=f"Unsupported message source: {source}",
        )

    translated = translator(raw_data)
    return {
        field_name: value.strip() if isinstance(value, str) else value
        for field_name, value in translated.items()
    }
