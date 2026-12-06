import json
from threading import get_ident

import pytest
from fastapi.testclient import TestClient

from adapter import main, pipeline
from adapter.services.tuition_repository import SqliteTuitionRateRepository
from shared.config import ADAPTER_DB_PATH
from shared.schemas import EnrichedMessage, FinanceMessage


class FakeRepository:
    def find_rate(self, course_id: str, semester: str):
        return {"price_per_credit": 500000, "currency": "VND"}


@pytest.fixture
def client():
    return TestClient(main.create_app(FakeRepository()))


def test_health_reports_adapter_service(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "adapter"}


def test_post_message_returns_pipeline_success(client, monkeypatch):
    expected = {
        "status": "success",
        "source": "academic",
        "stages": {"raw_input": "{}"},
        "finance_response": {"status": "accepted"},
    }
    monkeypatch.setattr(main, "process_message", lambda *args: expected)

    response = client.post(
        "/api/messages/academic",
        content="{}",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )

    assert response.status_code == 200
    assert response.json() == expected


@pytest.mark.parametrize(
    ("source", "content_type"),
    [
        ("academic", "application/xml"),
        ("portal", "application/json"),
        ("legacy", "application/json"),
    ],
)
def test_wrong_content_type_returns_direct_ingress_error(
    client, source, content_type
):
    response = client.post(
        f"/api/messages/{source}",
        content="message",
        headers={"Content-Type": content_type},
    )

    assert response.status_code == 415
    body = response.json()
    assert body["status"] == "failed"
    assert body["failed_stage"] == "ingress"
    assert body["error_code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert body["finance_delivery"] == "not_sent"
    assert body["stages"] == {}
    assert "detail" not in response.json()


def test_unknown_source_returns_400(client):
    response = client.post(
        "/api/messages/unknown",
        content="{}",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json()["error_code"] == "UNSUPPORTED_SOURCE"
    assert response.json()["finance_delivery"] == "not_sent"


def test_pipeline_error_is_returned_without_detail_wrapper(client, monkeypatch):
    error_body = {
        "status": "failed",
        "failed_stage": "validation",
        "error_code": "MISSING_REQUIRED_FIELD",
        "message": "Missing student_id",
        "finance_delivery": "not_sent",
        "stages": {"raw_input": "{}", "normalized": {}},
    }
    monkeypatch.setattr(main, "process_message", lambda *args: error_body)

    response = client.post(
        "/api/messages/academic",
        content="{}",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json() == error_body
    assert "detail" not in response.json()


@pytest.mark.parametrize(
    ("error_code", "expected_status"),
    [
        ("INVALID_FORMAT", 400),
        ("INVALID_FIELD_VALUE", 422),
        ("RATE_NOT_FOUND", 422),
        ("REGISTRATION_CONFLICT", 409),
        ("FILTER_ERROR", 500),
        ("INTERNAL_ERROR", 500),
        ("FINANCE_REJECTED", 502),
        ("DATABASE_ERROR", 503),
        ("FINANCE_UNAVAILABLE", 503),
        ("FINANCE_TIMEOUT", 504),
    ],
)
def test_pipeline_error_codes_map_to_contract_http_status(
    client, monkeypatch, error_code, expected_status
):
    result = {
        "status": "failed",
        "failed_stage": "test",
        "error_code": error_code,
        "message": "test error",
        "finance_delivery": "not_sent",
        "stages": {},
    }
    monkeypatch.setattr(main, "process_message", lambda *args: result)

    response = client.post(
        "/api/messages/academic",
        content="{}",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == expected_status
    assert response.json() == result


def test_invalid_utf8_returns_ingress_format_error(client):
    response = client.post(
        "/api/messages/academic",
        content=b"\xff",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json()["error_code"] == "INVALID_FORMAT"
    assert response.json()["failed_stage"] == "ingress"


def test_default_app_uses_configured_sqlite_tuition_repository():
    app = main.create_app()

    repository = app.state.tuition_repository
    assert isinstance(repository, SqliteTuitionRateRepository)
    assert repository.db_path == ADAPTER_DB_PATH


def test_create_app_preserves_repository_dependency_injection():
    repository = FakeRepository()

    app = main.create_app(repository)

    assert app.state.tuition_repository is repository


@pytest.mark.parametrize(
    ("raw_data", "expected_status", "expected_code"),
    [
        ('{"credit":NaN}', 400, "INVALID_FORMAT"),
        ('{"credit":Infinity}', 400, "INVALID_FORMAT"),
        ('{"studentName":-Infinity}', 400, "INVALID_FORMAT"),
        ('{"metadata":{"score":NaN}}', 400, "INVALID_FORMAT"),
        ('{"credit":1e999}', 422, "INVALID_FIELD_VALUE"),
        ('{"studentName":1e999}', 422, "INVALID_FIELD_VALUE"),
    ],
)
def test_non_finite_json_is_rejected_by_real_adapter_pipeline(
    client, raw_data, expected_status, expected_code
):
    response = client.post(
        "/api/messages/academic",
        content=raw_data,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == expected_status
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["status"] == "failed"
    assert body["failed_stage"] == "translator"
    assert body["error_code"] == expected_code
    assert body["finance_delivery"] == "not_sent"
    assert set(body["stages"]) == {"raw_input"}
    json.dumps(body, allow_nan=False)


def test_finite_json_type_error_uses_real_translator_validator_pipeline(client):
    response = client.post(
        "/api/messages/academic",
        json={
            "registrationId": "REG001",
            "studentId": "SV001",
            "courseId": "INT1306",
            "credit": 3,
            "semester": "2026-1",
            "studentName": 1.5,
        },
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["failed_stage"] == "validation"
    assert response.json()["error_code"] == "INVALID_FIELD_VALUE"
    assert set(response.json()["stages"]) == {"raw_input", "normalized"}


@pytest.mark.parametrize(
    ("source", "content_type"),
    [
        ("academic", "application/json"),
        ("portal", "application/xml"),
        ("legacy", "text/csv"),
    ],
)
@pytest.mark.parametrize("credit_text", ["9" * 5000, "-1", "0", "3.5"])
def test_credit_values_return_validation_error_not_internal_error(
    client, source, content_type, credit_text
):
    if source == "academic":
        raw_data = (
            '{"registrationId":"REG001","studentId":"SV001",'
            '"studentName":"Student","courseId":"INT1306",'
            f'"credit":{credit_text},"semester":"2026-1"'
            '} '
        )
    elif source == "portal":
        raw_data = (
            "<registration><id>REG001</id><student><code>SV001</code>"
            "<name>Student</name></student><subject><code>INT1306</code>"
            f"<credits>{credit_text}</credits></subject>"
            "<term>2026-1</term></registration>"
        )
    else:
        raw_data = (
            "reg_id,msv,ho_ten,mhp,so_tc,hoc_ky,email\n"
            f"REG001,SV001,Student,INT1306,{credit_text},2026-1,"
            "student@example.test"
        )

    response = client.post(
        f"/api/messages/{source}",
        content=raw_data,
        headers={"Content-Type": content_type},
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["status"] == "failed"
    assert body["error_code"] == "INVALID_FIELD_VALUE"
    assert body["finance_delivery"] == "not_sent"
    assert body["failed_stage"] in {"translator", "validation"}
    json.dumps(body, allow_nan=False)


def test_pipeline_exception_uses_unknown_delivery(client, monkeypatch):
    def fail_pipeline(*args):
        raise RuntimeError("internal diagnostic must stay out of response")

    monkeypatch.setattr(main, "process_message", fail_pipeline)

    response = client.post(
        "/api/messages/academic",
        content="{}",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 500
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["error_code"] == "INTERNAL_ERROR"
    assert body["finance_delivery"] == "unknown"
    assert body["stages"] == {}
    assert "internal diagnostic" not in body["message"]


def test_response_serialization_error_preserves_finance_acceptance(
    monkeypatch,
):
    monkeypatch.setattr(
        pipeline,
        "enrich",
        lambda message, repository: EnrichedMessage.model_validate(
            {
                **message.model_dump(),
                "price_per_credit": 500000,
                "tuition_amount": message.credits * 500000,
                "currency": "VND",
            }
        ),
    )
    monkeypatch.setattr(
        pipeline,
        "filter_message",
        lambda message: FinanceMessage.model_validate(
            {
                field: getattr(message, field)
                for field in FinanceMessage.model_fields
            }
        ),
    )
    monkeypatch.setattr(
        pipeline,
        "send_to_finance",
        lambda message: {
            "status": "accepted",
            "transaction_id": 1,
            "registration_id": message.registration_id,
            "tuition_amount": message.tuition_amount,
            "extra": float("nan"),
        },
    )
    client = TestClient(main.create_app(FakeRepository()))

    response = client.post(
        "/api/messages/academic",
        json={
            "registrationId": "REG001",
            "studentId": "SV001",
            "studentName": "Student",
            "courseId": "INT1306",
            "credit": 3,
            "semester": "2026-1",
        },
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 500
    body = response.json()
    assert body["failed_stage"] == "response"
    assert body["error_code"] == "INTERNAL_ERROR"
    assert body["finance_delivery"] == "accepted"
    assert set(body["stages"]) == {
        "raw_input",
        "normalized",
        "validated",
        "enriched",
        "filtered",
    }
    json.dumps(body, allow_nan=False)


@pytest.mark.parametrize("escaped_surrogate", [r"\ud800", r"\udfff"])
@pytest.mark.parametrize("field", ["studentName", "studentId"])
def test_api_rejects_lone_surrogate_json_values(client, escaped_surrogate, field):
    raw_data = (
        '{"registrationId":"REG-SURROGATE","studentId":"SV001",'
        '"studentName":"Valid Name","courseId":"INT1306",'
        '"credit":3,"semester":"2026-1","' + field + '":"'
        + escaped_surrogate + '"}'
    )

    response = client.post(
        "/api/messages/academic",
        content=raw_data,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["error_code"] == "INVALID_FIELD_VALUE"
    assert body["finance_delivery"] == "not_sent"
    assert body["stages"]["raw_input"] == raw_data
    assert response.content.decode("utf-8")


def test_api_response_fallback_keeps_utf8_stages_and_finance_delivery(
    client, monkeypatch
):
    monkeypatch.setattr(
        main,
        "process_message",
        lambda *args: {
            "status": "success",
            "source": "academic",
            "finance_delivery": "accepted",
            "stages": {
                "raw_input": "{}",
                "validated": {"student_name": "Trần An 😊"},
                "invalid": {"student_name": "\ud800"},
            },
            "finance_response": {"status": "accepted"},
        },
    )

    response = client.post(
        "/api/messages/academic",
        content="{}",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 500
    assert response.content.decode("utf-8")
    body = response.json()
    assert body["status"] == "failed"
    assert body["error_code"] == "INTERNAL_ERROR"
    assert body["finance_delivery"] == "accepted"
    assert body["stages"] == {
        "raw_input": "{}",
        "validated": {"student_name": "Trần An 😊"},
    }


def test_response_serialization_error_omits_only_unserializable_stage(
    client, monkeypatch
):
    monkeypatch.setattr(
        main,
        "process_message",
        lambda *args: {
            "status": "failed",
            "failed_stage": "validation",
            "error_code": "INVALID_FIELD_VALUE",
            "message": "Invalid field",
            "finance_delivery": "not_sent",
            "stages": {
                "raw_input": "{}",
                "normalized": {"student_name": float("nan")},
            },
        },
    )

    response = client.post(
        "/api/messages/academic",
        content="{}",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 500
    body = response.json()
    assert body["finance_delivery"] == "not_sent"
    assert body["stages"] == {"raw_input": "{}"}
    json.dumps(body, allow_nan=False)


def test_sync_pipeline_runs_outside_event_loop_thread(monkeypatch):
    app = main.create_app(FakeRepository())
    event_loop_thread = {}

    @app.get("/_test/event-loop-thread")
    async def get_event_loop_thread():
        event_loop_thread["id"] = get_ident()
        return {"status": "ok"}

    monkeypatch.setattr(
        main,
        "process_message",
        lambda *args: {
            "status": "success",
            "source": "academic",
            "stages": {},
            "finance_response": {"pipeline_thread_id": get_ident()},
        },
    )
    client = TestClient(app)

    assert client.get("/_test/event-loop-thread").status_code == 200
    response = client.post(
        "/api/messages/academic",
        content="{}",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 200
    assert response.json()["finance_response"]["pipeline_thread_id"] != (
        event_loop_thread["id"]
    )


@pytest.mark.parametrize(
    ("source", "content_type"),
    [
        ("academic", "application/json"),
        ("portal", "application/xml"),
        ("legacy", "text/csv"),
    ],
)
def test_empty_source_body_returns_contract_error(client, source, content_type):
    response = client.post(
        f"/api/messages/{source}",
        content="",
        headers={"Content-Type": content_type},
    )

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["error_code"] == "INVALID_FORMAT"
    assert body["finance_delivery"] == "not_sent"
    assert body["stages"] == {"raw_input": ""}


def test_missing_required_fields_return_validation_error_from_pipeline(client):
    response = client.post(
        "/api/messages/academic",
        json={"registrationId": "REG001"},
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["failed_stage"] == "validation"
    assert body["error_code"] == "MISSING_REQUIRED_FIELD"
    assert body["finance_delivery"] == "not_sent"
    assert set(body["stages"]) == {"raw_input", "normalized"}
