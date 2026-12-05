import json

import pytest
from fastapi.testclient import TestClient

from adapter import main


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


def test_unconfigured_repository_returns_internal_error():
    client = TestClient(main.create_app())

    response = client.post(
        "/api/messages/academic",
        content=json.dumps({"registrationId": "REG001"}),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 500
    assert response.json()["error_code"] == "INTERNAL_ERROR"
    assert response.json()["finance_delivery"] == "not_sent"
