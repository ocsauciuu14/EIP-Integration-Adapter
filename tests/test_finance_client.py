"""Kiem thu Finance Client.

SV3 - Application Integration.

Cac test mo phong HTTPX de kiem tra:
- Gui dung endpoint va payload.
- Phan biet cac loai loi FINANCE_UNAVAILABLE,
  FINANCE_TIMEOUT, FINANCE_REJECTED, REGISTRATION_CONFLICT.
- finance_delivery dung theo quy dinh data_contract.md.

Khong can Finance dang chay de chay cac test nay.
"""

import httpx
import pytest

from adapter.services import finance_client
from adapter.services.finance_client import (
    FinanceClient,
    send_to_finance,
)
from shared.errors import IntegrationError
from shared.schemas import FinanceMessage


MESSAGE = FinanceMessage(
    registration_id="REG001",
    student_id="SV001",
    course_id="INT1306",
    credits=3,
    semester="2026-1",
    price_per_credit=500000,
    tuition_amount=1500000,
    currency="VND"
)

ACCEPTED_BODY = {
    "status": "accepted",
    "transaction_id": 1,
    "registration_id": "REG001",
    "tuition_amount": 1500000
}


class FakeResponse:
    """Phong vien HTTPX Response cho viec kiem thu."""

    def __init__(
        self,
        status_code: int,
        json_body=None,
        text: str = ""
    ):
        self.status_code = status_code
        self._json_body = json_body
        self.text = text or (
            str(json_body)
            if json_body is not None
            else ""
        )

    def json(self):
        if self._json_body is None:
            raise ValueError("Khong phai JSON")

        return self._json_body


class FakeClient:
    """Phong vien httpx.Client ghi lai request."""

    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def post(self, url, json=None, headers=None):
        self.calls.append({
            "url": url,
            "json": json,
            "headers": headers
        })

        if self.error is not None:
            raise self.error

        return self.response


@pytest.fixture
def fake_client_factory(monkeypatch):
    """Cung cap FakeClient thay the httpx.Client."""

    def factory(response=None, error=None):
        fake = FakeClient(response, error)

        def fake_client(*args, **kwargs):
            return fake

        monkeypatch.setattr(
            finance_client.httpx,
            "Client",
            fake_client
        )

        return fake

    return factory


@pytest.fixture
def client() -> FinanceClient:
    """Finance Client tro toi dia chi gia lap."""
    return FinanceClient(
        base_url="http://127.0.0.1:8001",
        timeout=5
    )


# ---------- Truong hop thanh cong ----------

def test_send_to_finance_success(
    fake_client_factory,
    client
):
    """Finance xac nhan ghi nhan thi tra ve phan hoi."""
    fake = fake_client_factory(
        response=FakeResponse(201, ACCEPTED_BODY)
    )

    result = client.send_to_finance(MESSAGE)

    assert result["status"] == "accepted"
    assert result["transaction_id"] == 1

    call = fake.calls[0]
    assert call["url"].endswith(
        "/api/finance/transactions"
    )
    assert call["headers"]["Content-Type"] == (
        "application/json"
    )
    assert call["json"]["registration_id"] == "REG001"
    assert call["json"]["tuition_amount"] == 1500000


def test_send_to_finance_accepts_duplicate_200(
    fake_client_factory,
    client
):
    """Giao dich trung lap (HTTP 200) van la thanh cong."""
    fake_client_factory(
        response=FakeResponse(200, ACCEPTED_BODY)
    )

    result = client.send_to_finance(MESSAGE)

    assert result["status"] == "accepted"


def test_send_to_finance_accepts_dict(
    fake_client_factory,
    client
):
    """Gui duoc khi truyen dictionary thay vi model."""
    fake_client_factory(
        response=FakeResponse(201, ACCEPTED_BODY)
    )

    payload = MESSAGE.model_dump()

    result = client.send_to_finance(payload)

    assert result["status"] == "accepted"


# ---------- Trường hợp lỗi ----------

def test_send_to_finance_timeout(
    fake_client_factory,
    client
):
    """Timeout tra FINANCE_TIMEOUT va delivery unknown."""
    fake_client_factory(
        error=httpx.TimeoutException("timeout")
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    error = info.value
    assert error.stage == "finance"
    assert error.code == "FINANCE_TIMEOUT"
    assert error.finance_delivery == "unknown"


def test_send_to_finance_connect_error(
    fake_client_factory,
    client
):
    """Khong ket noi duoc Finance tra not_sent."""
    fake_client_factory(
        error=httpx.ConnectError("refused")
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    error = info.value
    assert error.code == "FINANCE_UNAVAILABLE"
    assert error.finance_delivery == "not_sent"


def test_send_to_finance_connect_timeout(
    fake_client_factory,
    client
):
    """ConnectTimeout follows the contract's timeout=unknown rule."""
    fake_client_factory(
        error=httpx.ConnectTimeout("connect timeout")
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    error = info.value
    assert error.code == "FINANCE_TIMEOUT"
    assert error.finance_delivery == "unknown"


def test_send_to_finance_conflict(
    fake_client_factory,
    client
):
    """HTTP 409 tra REGISTRATION_CONFLICT va delivery rejected."""
    fake_client_factory(
        response=FakeResponse(
            409,
            {
                "status": "failed",
                "failed_stage": "finance",
                "error_code": "REGISTRATION_CONFLICT",
                "message": "Da ton tai"
            }
        )
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    error = info.value
    assert error.code == "REGISTRATION_CONFLICT"
    assert error.finance_delivery == "rejected"
    assert "Da ton tai" in error.message


def test_send_to_finance_rejected_422(
    fake_client_factory,
    client
):
    """HTTP 422 tra FINANCE_REJECTED va delivery rejected."""
    fake_client_factory(
        response=FakeResponse(
            422,
            {
                "status": "failed",
                "failed_stage": "finance",
                "error_code": "INVALID_FIELD_VALUE",
                "message": "Du lieu khong hop le"
            }
        )
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    error = info.value
    assert error.code == "FINANCE_REJECTED"
    assert error.finance_delivery == "rejected"


def test_send_to_finance_rejected_503(
    fake_client_factory,
    client
):
    fake_client_factory(
        response=FakeResponse(
            503,
            {
                "status": "failed",
                "failed_stage": "finance",
                "error_code": "DATABASE_ERROR",
                "message": "Finance unavailable"
            }
        )
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    assert info.value.code == "FINANCE_REJECTED"
    assert info.value.finance_delivery == "rejected"


@pytest.mark.parametrize(
    ("status_code", "error_code"),
    [
        (400, "INVALID_FORMAT"),
        (415, "UNSUPPORTED_MEDIA_TYPE"),
    ],
)
def test_send_to_finance_rejected_confirmed_request_error(
    fake_client_factory,
    client,
    status_code,
    error_code,
):
    fake_client_factory(
        response=FakeResponse(
            status_code,
            {
                "status": "failed",
                "failed_stage": "finance",
                "error_code": error_code,
                "message": "Request rejected",
            },
        )
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    assert info.value.code == "FINANCE_REJECTED"
    assert info.value.finance_delivery == "rejected"
    assert info.value.message == "Request rejected"


@pytest.mark.parametrize(
    ("status_code", "body", "text"),
    [
        (400, None, ""),
        (400, {"error_code": "INVALID_FORMAT"}, ""),
        (400, {"status": "failed", "failed_stage": "finance", "error_code": "UNSUPPORTED_MEDIA_TYPE", "message": "wrong code"}, ""),
        (400, "not a response object", ""),
        (400, None, "not JSON"),
        (409, None, ""),
        (409, {"error_code": "REGISTRATION_CONFLICT"}, ""),
        (409, {"status": "failed", "failed_stage": "finance", "error_code": "INVALID_FIELD_VALUE", "message": "wrong code"}, ""),
        (409, "not a response object", ""),
        (409, None, "not JSON"),
        (422, None, ""),
        (422, {"error_code": "INVALID_FIELD_VALUE"}, ""),
        (422, {"status": "failed", "failed_stage": "finance", "error_code": "DATABASE_ERROR", "message": "wrong code"}, ""),
        (422, [], ""),
        (422, None, "not JSON"),
        (415, None, ""),
        (415, {"error_code": "UNSUPPORTED_MEDIA_TYPE"}, ""),
        (415, {"status": "failed", "failed_stage": "finance", "error_code": "INVALID_FORMAT", "message": "wrong code"}, ""),
        (415, "not a response object", ""),
        (415, None, "not JSON"),
        (503, None, ""),
        (503, {"error_code": "DATABASE_ERROR"}, ""),
        (503, {"status": "failed", "failed_stage": "finance", "error_code": "INVALID_FIELD_VALUE", "message": "wrong code"}, ""),
        (503, "not a response object", ""),
        (503, None, "not JSON"),
    ]
)
def test_unconfirmed_error_response_is_unknown(
    fake_client_factory,
    client,
    status_code,
    body,
    text
):
    fake_client_factory(
        response=FakeResponse(status_code, body, text)
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    assert info.value.code == "FINANCE_REJECTED"
    assert info.value.finance_delivery == "unknown"


def test_send_to_finance_invalid_response(
    fake_client_factory,
    client
):
    """Response khong dung mau tra FINANCE_REJECTED unknown."""
    fake_client_factory(
        response=FakeResponse(
            200,
            {"status": "accepted"}
        )
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    error = info.value
    assert error.code == "FINANCE_REJECTED"
    assert error.finance_delivery == "unknown"


@pytest.mark.parametrize("transaction_id", [0, -1, True])
def test_send_to_finance_rejects_invalid_transaction_id(
    fake_client_factory,
    client,
    transaction_id
):
    body = dict(ACCEPTED_BODY)
    body["transaction_id"] = transaction_id
    fake_client_factory(response=FakeResponse(201, body))

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    assert info.value.finance_delivery == "unknown"


@pytest.mark.parametrize("tuition_amount", ["1500000", True, 999])
def test_send_to_finance_rejects_invalid_tuition_amount(
    fake_client_factory,
    client,
    tuition_amount
):
    body = dict(ACCEPTED_BODY)
    body["tuition_amount"] = tuition_amount
    fake_client_factory(response=FakeResponse(201, body))

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    assert info.value.finance_delivery == "unknown"


def test_send_to_finance_mismatched_amount(
    fake_client_factory,
    client
):
    """Hoc phi khong khop thong diep da gui bi tu choi."""
    body = dict(ACCEPTED_BODY)
    body["tuition_amount"] = 999

    fake_client_factory(
        response=FakeResponse(201, body)
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    assert info.value.finance_delivery == "unknown"


def test_send_to_finance_mismatched_registration(
    fake_client_factory,
    client
):
    """registration_id khong khop bi tu choi."""
    body = dict(ACCEPTED_BODY)
    body["registration_id"] = "REG999"

    fake_client_factory(
        response=FakeResponse(201, body)
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    assert info.value.code == "FINANCE_REJECTED"


def test_send_to_finance_non_json_response(
    fake_client_factory,
    client
):
    """Response khong phai JSON bi xu ly an toan."""
    fake_client_factory(
        response=FakeResponse(
            500,
            text="Internal Server Error"
        )
    )

    with pytest.raises(IntegrationError) as info:
        client.send_to_finance(MESSAGE)

    error = info.value
    assert error.code == "FINANCE_REJECTED"
    assert error.finance_delivery == "unknown"


def test_send_to_finance_no_retry(
    fake_client_factory,
    client
):
    """Khong tu dong gui lai khi gap loi."""
    fake = fake_client_factory(
        error=httpx.ConnectError("refused")
    )

    with pytest.raises(IntegrationError):
        client.send_to_finance(MESSAGE)

    assert len(fake.calls) == 1


def test_module_level_send_to_finance_uses_configured_client(monkeypatch):
    class StubClient:
        def send_to_finance(self, message):
            assert message is MESSAGE
            return {"status": "accepted"}

    monkeypatch.setattr(
        finance_client,
        "get_client",
        lambda: StubClient()
    )

    assert send_to_finance(MESSAGE) == {"status": "accepted"}
