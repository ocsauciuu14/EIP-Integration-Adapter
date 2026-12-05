import json
from pathlib import Path

import pytest

from adapter.patterns.normalizer import normalize
from shared.errors import IntegrationError


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_CANONICAL = json.loads(
    (PROJECT_ROOT / "samples" / "expected" / "canonical.json").read_text(
        encoding="utf-8"
    )
)


@pytest.mark.parametrize(
    ("source", "sample_name"),
    [
        ("academic", "academic.json"),
        ("portal", "portal.xml"),
        ("legacy", "legacy.csv"),
    ],
)
def test_all_sources_normalize_to_canonical_sample(source, sample_name):
    raw_data = (
        PROJECT_ROOT / "samples" / "input" / sample_name
    ).read_text(encoding="utf-8")

    assert normalize(source, raw_data) == EXPECTED_CANONICAL


def test_normalize_trims_strings_without_coercing_invalid_credit():
    raw_data = json.dumps(
        {
            "registrationId": " REG001 ",
            "studentId": " SV001 ",
            "courseId": " INT1306 ",
            "credit": 3.5,
            "semester": " 2026-1 ",
        }
    )

    result = normalize("academic", raw_data)

    assert result["registration_id"] == "REG001"
    assert result["student_id"] == "SV001"
    assert result["course_id"] == "INT1306"
    assert result["semester"] == "2026-1"
    assert result["credits"] == 3.5


def test_normalize_preserves_missing_required_field():
    result = normalize("academic", '{"registrationId":"REG001"}')

    assert "student_id" not in result


def test_unsupported_source_raises_unsupported_source():
    with pytest.raises(IntegrationError) as error_info:
        normalize("unknown", "message")

    assert error_info.value.code == "UNSUPPORTED_SOURCE"
