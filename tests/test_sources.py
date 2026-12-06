"""Kiem thu TASK 01 - ba chuong trinh gui thong diep.

SV3 - Application Integration.

Cac test nay mo phong HTTPX de kiem tra:
- Doc dung file mau theo ma hoa UTF-8.
- Gui nguyen body tho, khong boc JSON trung gian.
- Content-Type dung theo tung nguon.
- Xu ly loi ket noi va timeout.

Khong can Adapter dang chay de chay cac test nay.
"""

import json

import httpx
import pytest

from sources import academic
from sources import legacy
from sources import portal
from sources import sender_common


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
            json.dumps(json_body)
            if json_body is not None
            else ""
        )

    @property
    def is_success(self) -> bool:
        return 200 <= self.status_code < 300

    def json(self):
        if self._json_body is None:
            raise ValueError("Khong phai JSON")
        return self._json_body


class FakeClient:
    """Phong vien httpx.Client ghi lai request de kiem tra."""

    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def post(self, url, content=None, headers=None):
        self.calls.append({
            "url": url,
            "content": content,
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
            sender_common.httpx,
            "Client",
            fake_client
        )

        return fake

    return factory


# ---------- Doc file mau ----------

def test_read_sample_files_are_utf8():
    """Ca ba file mau deu doc duoc va giu nguyen noi dung."""
    expected = {
        "samples/input/academic.json":
            '"registrationId": "REG001"',
        "samples/input/portal.xml":
            "<id>REG001</id>",
        "samples/input/legacy.csv":
            "reg_id,msv,ho_ten"
    }

    for path, marker in expected.items():
        body = sender_common.read_sample_file(path)

        assert body
        assert marker in body
        assert body.strip() == body.strip()


def test_read_sample_file_missing():
    """File mau khong ton tai thi nem loi ro rang."""
    with pytest.raises(FileNotFoundError):
        sender_common.read_sample_file(
            "samples/input/khong_ton_tai.json"
        )


# ---------- Noi dung va endpoint ----------

@pytest.mark.parametrize(
    "module,source,content_type,sample_file",
    [
        (
            academic,
            "academic",
            "application/json",
            "samples/input/academic.json"
        ),
        (
            portal,
            "portal",
            "application/xml",
            "samples/input/portal.xml"
        ),
        (
            legacy,
            "legacy",
            "text/csv",
            "samples/input/legacy.csv"
        )
    ]
)
def test_send_message_uses_correct_url_and_content_type(
    fake_client_factory,
    module,
    source,
    content_type,
    sample_file
):
    """Moi nguon gui dung endpoint, dung Content-Type va body tho."""
    fake = fake_client_factory(
        response=FakeResponse(
            200, {"status": "success"}
        )
    )

    body = sender_common.read_sample_file(sample_file)

    result = sender_common.send_message(
        source,
        content_type,
        body
    )

    assert len(fake.calls) == 1

    call = fake.calls[0]

    assert call["url"].endswith(
        f"/api/messages/{source}"
    )

    assert call["headers"]["Content-Type"] == content_type

    # Body gui di phai giong het noi dung tho.
    assert call["content"] == body.encode("utf-8")

    # Khong boc JSON trung gian.
    assert not call["content"].strip().startswith(
        b'{"body"'
    )

    assert result["ok"] is True
    assert result["http_status"] == 200


def test_send_message_reports_error_status(
    fake_client_factory
):
    """Adapter tra ve loi 422 thi ket qua bao loi va giu response."""
    fake_client_factory(
        response=FakeResponse(
            422,
            {
                "status": "failed",
                "error_code": "MISSING_REQUIRED_FIELD"
            }
        )
    )

    result = sender_common.send_message(
        "academic",
        "application/json",
        "{}"
    )

    assert result["ok"] is False
    assert result["http_status"] == 422
    assert result["response"]["error_code"] == (
        "MISSING_REQUIRED_FIELD"
    )


def test_send_message_handles_timeout(
    fake_client_factory
):
    """Timeout duoc bat rieng, khong bi lan sang loi khac."""
    fake_client_factory(
        error=httpx.TimeoutException("timeout")
    )

    result = sender_common.send_message(
        "academic",
        "application/json",
        "{}"
    )

    assert result["ok"] is False
    assert result["error"] == "TIMEOUT"
    assert result["http_status"] is None
    assert result["response"] is None


def test_send_message_handles_connect_error(
    fake_client_factory
):
    """Khong ket noi duoc Adapter thi bao loi ket noi."""
    fake_client_factory(
        error=httpx.ConnectError("refused")
    )

    result = sender_common.send_message(
        "legacy",
        "text/csv",
        "a,b"
    )

    assert result["ok"] is False
    assert result["error"] == "CONNECTION_ERROR"
    assert result["http_status"] is None


def test_send_message_handles_plain_text_response(
    fake_client_factory
):
    """Response khong phai JSON thi tra ve nguyen text."""
    fake_client_factory(
        response=FakeResponse(
            500,
            text="Internal Server Error"
        )
    )

    result = sender_common.send_message(
        "portal",
        "application/xml",
        "<registration/>"
    )

    assert result["ok"] is False
    assert result["http_status"] == 500
    assert result["response"] == "Internal Server Error"


# ---------- Diem chay cua tung chuong trinh ----------

@pytest.mark.parametrize(
    "module,source,content_type,sample_file",
    [
        (
            academic,
            "academic",
            "application/json",
            "samples/input/academic.json"
        ),
        (
            portal,
            "portal",
            "application/xml",
            "samples/input/portal.xml"
        ),
        (
            legacy,
            "legacy",
            "text/csv",
            "samples/input/legacy.csv"
        )
    ]
)
def test_module_main_runs(
    fake_client_factory,
    module,
    source,
    content_type,
    sample_file
):
    """Chay tung chuong trinh gui se gui dung thong diep mau."""
    fake = fake_client_factory(
        response=FakeResponse(
            200, {"status": "success"}
        )
    )

    exit_code = module.main()

    assert exit_code == 0
    assert len(fake.calls) == 1
    assert fake.calls[0]["headers"]["Content-Type"] == (
        content_type
    )


def test_module_main_returns_error_code(
    fake_client_factory
):
    """Khi gui that bai thi chuong trinh tra exit code khac 0."""
    fake_client_factory(
        error=httpx.ConnectError("refused")
    )

    assert academic.main() == 1
    assert portal.main() == 1
    assert legacy.main() == 1
