import json
from pathlib import Path

import pytest

from adapter import pipeline
from shared.errors import IntegrationError
from shared.schemas import CanonicalMessage, EnrichedMessage, FinanceMessage


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CANONICAL_DATA = json.loads(
    (PROJECT_ROOT / "samples" / "expected" / "canonical.json").read_text(
        encoding="utf-8"
    )
)
ENRICHED_DATA = json.loads(
    (PROJECT_ROOT / "samples" / "expected" / "enriched.json").read_text(
        encoding="utf-8"
    )
)
FINANCE_DATA = json.loads(
    (PROJECT_ROOT / "samples" / "expected" / "finance.json").read_text(
        encoding="utf-8"
    )
)


class FakeRepository:
    def find_rate(self, course_id: str, semester: str):
        return {"price_per_credit": 500000, "currency": "VND"}


def test_process_message_runs_pipeline_and_records_actual_stages(monkeypatch):
    calls = []

    def fake_normalize(source, raw_data):
        calls.append("normalizer")
        return CANONICAL_DATA

    def fake_validate(message):
        calls.append("validation")
        return CanonicalMessage.model_validate(message)

    def fake_enrich(message, repository):
        calls.append("content_enricher")
        assert repository is fake_repository
        return EnrichedMessage.model_validate(ENRICHED_DATA)

    def fake_filter(message):
        calls.append("content_filter")
        return FinanceMessage.model_validate(FINANCE_DATA)

    def fake_send(message):
        calls.append("finance")
        return {
            "status": "accepted",
            "transaction_id": 1,
            "registration_id": "REG001",
            "tuition_amount": 1500000,
        }

    fake_repository = FakeRepository()
    monkeypatch.setattr(pipeline, "normalize", fake_normalize)
    monkeypatch.setattr(pipeline, "validate", fake_validate)
    monkeypatch.setattr(pipeline, "enrich", fake_enrich)
    monkeypatch.setattr(pipeline, "filter_message", fake_filter)
    monkeypatch.setattr(pipeline, "send_to_finance", fake_send)

    response = pipeline.process_message("academic", "raw body", fake_repository)

    assert calls == [
        "normalizer",
        "validation",
        "content_enricher",
        "content_filter",
        "finance",
    ]
    assert response["status"] == "success"
    assert response["stages"] == {
        "raw_input": "raw body",
        "normalized": CANONICAL_DATA,
        "validated": CANONICAL_DATA,
        "enriched": ENRICHED_DATA,
        "filtered": FINANCE_DATA,
    }


def test_pipeline_stops_after_validation_error(monkeypatch):
    called_after_validation = []

    def fail_validation(message):
        raise IntegrationError(
            stage="validation",
            code="MISSING_REQUIRED_FIELD",
            message="Missing student_id",
        )

    monkeypatch.setattr(pipeline, "normalize", lambda source, raw: CANONICAL_DATA)
    monkeypatch.setattr(pipeline, "validate", fail_validation)
    monkeypatch.setattr(
        pipeline,
        "enrich",
        lambda message, repository: called_after_validation.append("enrich"),
    )

    response = pipeline.process_message("academic", "raw body", FakeRepository())

    assert response["failed_stage"] == "validation"
    assert response["error_code"] == "MISSING_REQUIRED_FIELD"
    assert response["finance_delivery"] == "not_sent"
    assert set(response["stages"]) == {"raw_input", "normalized"}
    assert called_after_validation == []


@pytest.mark.parametrize(
    ("failing_stage", "expected_stages"),
    [
        (
            "content_enricher",
            {"raw_input", "normalized", "validated"},
        ),
        (
            "content_filter",
            {"raw_input", "normalized", "validated", "enriched"},
        ),
    ],
)
def test_pipeline_stops_after_enricher_or_filter_error(
    monkeypatch, failing_stage, expected_stages
):
    finance_calls = []
    monkeypatch.setattr(pipeline, "normalize", lambda source, raw: CANONICAL_DATA)
    monkeypatch.setattr(
        pipeline,
        "validate",
        lambda message: CanonicalMessage.model_validate(message),
    )

    def run_enricher(message, repository):
        if failing_stage == "content_enricher":
            raise IntegrationError(
                stage="content_enricher",
                code="RATE_NOT_FOUND",
                message="Rate not found",
            )
        return EnrichedMessage.model_validate(ENRICHED_DATA)

    def run_filter(message):
        raise IntegrationError(
            stage="content_filter",
            code="FILTER_ERROR",
            message="Filter failed",
        )

    monkeypatch.setattr(pipeline, "enrich", run_enricher)
    monkeypatch.setattr(pipeline, "filter_message", run_filter)
    monkeypatch.setattr(
        pipeline,
        "send_to_finance",
        lambda message: finance_calls.append(message),
    )

    response = pipeline.process_message("academic", "raw body", FakeRepository())

    assert response["failed_stage"] == failing_stage
    assert response["finance_delivery"] == "not_sent"
    assert set(response["stages"]) == expected_stages
    assert finance_calls == []


@pytest.mark.parametrize(
    ("delivery", "expected_delivery"),
    [(None, "unknown"), ("rejected", "rejected"), ("unknown", "unknown")],
)
def test_finance_error_preserves_delivery_state(
    monkeypatch, delivery, expected_delivery
):
    monkeypatch.setattr(pipeline, "normalize", lambda source, raw: CANONICAL_DATA)
    monkeypatch.setattr(
        pipeline,
        "validate",
        lambda message: CanonicalMessage.model_validate(message),
    )
    monkeypatch.setattr(
        pipeline,
        "enrich",
        lambda message, repository: EnrichedMessage.model_validate(ENRICHED_DATA),
    )
    monkeypatch.setattr(
        pipeline,
        "filter_message",
        lambda message: FinanceMessage.model_validate(FINANCE_DATA),
    )

    def fail_finance(message):
        raise IntegrationError(
            stage="finance",
            code="FINANCE_TIMEOUT",
            message="Finance result is uncertain",
            finance_delivery=delivery,
        )

    monkeypatch.setattr(pipeline, "send_to_finance", fail_finance)

    response = pipeline.process_message("academic", "raw body", FakeRepository())

    assert response["failed_stage"] == "finance"
    assert response["finance_delivery"] == expected_delivery
    assert set(response["stages"]) == {
        "raw_input",
        "normalized",
        "validated",
        "enriched",
        "filtered",
    }


def test_unexpected_error_after_finance_acceptance_keeps_accepted(monkeypatch):
    monkeypatch.setattr(pipeline, "normalize", lambda source, raw: CANONICAL_DATA)
    monkeypatch.setattr(
        pipeline,
        "validate",
        lambda message: CanonicalMessage.model_validate(message),
    )
    monkeypatch.setattr(
        pipeline,
        "enrich",
        lambda message, repository: EnrichedMessage.model_validate(ENRICHED_DATA),
    )
    monkeypatch.setattr(
        pipeline,
        "filter_message",
        lambda message: FinanceMessage.model_validate(FINANCE_DATA),
    )
    monkeypatch.setattr(
        pipeline,
        "send_to_finance",
        lambda message: {"status": "accepted"},
    )
    monkeypatch.setattr(
        pipeline,
        "_success_response",
        lambda source, stages, finance_response: (_ for _ in ()).throw(
            RuntimeError("local failure")
        ),
    )

    response = pipeline.process_message("academic", "raw body", FakeRepository())

    assert response["error_code"] == "INTERNAL_ERROR"
    assert response["failed_stage"] == "response"
    assert response["finance_delivery"] == "accepted"
