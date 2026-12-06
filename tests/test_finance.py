"""Kiem thu Finance Repository va Finance API.

SV3 - Application Integration.

Cac test su dung database thu nghiem rieng (tmp_path),
khong anh huong database phat trien.
"""

import sqlite3

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from finance.main import app
from finance.repository import (
    FinanceRepository,
    FinanceRepositoryError,
    TransactionConflict
)
from shared.config import BASE_DIR


CLIENT = TestClient(app)


# ---------- Fixture database thu nghiem ----------

@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """Tao database Finance thu nghiem voi schema dung chung."""
    path = tmp_path / "finance_test.db"

    schema = (
        BASE_DIR / "database" / "init_finance.sql"
    ).read_text(encoding="utf-8-sig")

    conn = sqlite3.connect(path)
    conn.executescript(schema)
    conn.commit()
    conn.close()

    return path


@pytest.fixture
def repository(db_path: Path) -> FinanceRepository:
    """Repository tro toi database thu nghiem."""
    return FinanceRepository(db_path)


@pytest.fixture
def client(db_path: Path, monkeypatch):
    """TestClient tro toi database thu nghiem."""
    import finance.main as finance_main

    monkeypatch.setattr(
        finance_main,
        "get_repository",
        lambda: FinanceRepository(db_path)
    )

    return CLIENT


VALID_PAYLOAD = {
    "registration_id": "REG001",
    "student_id": "SV001",
    "course_id": "INT1306",
    "credits": 3,
    "semester": "2026-1",
    "price_per_credit": 500000,
    "tuition_amount": 1500000,
    "currency": "VND"
}


# ---------- Repository ----------

def test_create_transaction(repository):
    """Ghi giao dich moi tra ve du lieu dung."""
    transaction, existed = repository.create_transaction(
        VALID_PAYLOAD
    )

    assert existed is False
    assert transaction["registration_id"] == "REG001"
    assert transaction["tuition_amount"] == 1500000
    assert transaction["transaction_id"] > 0
    assert transaction["created_at"]


def test_create_transaction_is_idempotent(repository):
    """Giao dich trung lap cung noi dung khong ghi lai."""
    first, _ = repository.create_transaction(VALID_PAYLOAD)
    second, existed = repository.create_transaction(
        VALID_PAYLOAD
    )

    assert existed is True
    assert second["transaction_id"] == first["transaction_id"]

    total = len(repository.list_transactions())
    assert total == 1


def test_create_transaction_conflict(repository):
    """Cung registration_id nhung noi dung khac bi bao conflict."""
    repository.create_transaction(VALID_PAYLOAD)

    other = dict(VALID_PAYLOAD)
    other["credits"] = 4
    other["tuition_amount"] = 2000000

    with pytest.raises(TransactionConflict) as info:
        repository.create_transaction(other)

    assert info.value.existing["registration_id"] == "REG001"


def test_concurrent_duplicate_transactions_are_idempotent(repository):
    """Two concurrent identical writes keep one transaction."""
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(
                repository.create_transaction,
                VALID_PAYLOAD
            )
            for _ in range(2)
        ]
        results = [future.result(timeout=10) for future in futures]

    assert sorted(existed for _, existed in results) == [False, True]
    assert results[0][0]["transaction_id"] == (
        results[1][0]["transaction_id"]
    )
    assert len(repository.list_transactions()) == 1


def test_concurrent_conflicting_transactions_return_conflict(repository):
    """Concurrent writes with different contents report a conflict."""
    conflicting_payload = dict(VALID_PAYLOAD)
    conflicting_payload["credits"] = 4
    conflicting_payload["tuition_amount"] = 2000000

    def create_or_conflict(payload):
        try:
            return repository.create_transaction(payload)
        except TransactionConflict as error:
            return error

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(create_or_conflict, payload)
            for payload in (VALID_PAYLOAD, conflicting_payload)
        ]
        results = [future.result(timeout=10) for future in futures]

    assert sum(isinstance(result, TransactionConflict) for result in results) == 1
    assert sum(
        isinstance(result, tuple) and result[1] is False
        for result in results
    ) == 1
    assert len(repository.list_transactions()) == 1


def test_list_transactions(repository):
    """Danh sach giao dich moi nhat truoc."""
    repository.create_transaction(VALID_PAYLOAD)

    second = dict(VALID_PAYLOAD)
    second["registration_id"] = "REG002"
    repository.create_transaction(second)

    transactions = repository.list_transactions()

    assert len(transactions) == 2
    assert transactions[0]["registration_id"] == "REG002"


def test_find_transaction_not_found(repository):
    """Khong tim thay giao dich tra ve None."""
    assert repository.find_transaction("NOPE") is None


def test_repository_error_on_missing_database(tmp_path):
    """Database khong ton tai bao loi ro rang."""
    bad = FinanceRepository(
        tmp_path / "khong_ton_tai.db"
    )

    with pytest.raises(FinanceRepositoryError):
        bad.list_transactions()


# ---------- Finance API ----------

def test_health(client):
    """Health check tra ve status ok."""
    response = client.get("/health")

    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "finance"


def test_create_transaction_api(client):
    """POST giao dich moi tra HTTP 201."""
    response = client.post(
        "/api/finance/transactions",
        json=VALID_PAYLOAD
    )

    assert response.status_code == 201

    body = response.json()
    assert body["status"] == "accepted"
    assert body["registration_id"] == "REG001"
    assert body["tuition_amount"] == 1500000
    assert isinstance(body["transaction_id"], int)


def test_create_transaction_api_duplicate(client):
    """Giao dich trung lap cung noi dung tra HTTP 200."""
    client.post(
        "/api/finance/transactions",
        json=VALID_PAYLOAD
    )

    response = client.post(
        "/api/finance/transactions",
        json=VALID_PAYLOAD
    )

    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "accepted"

    listing = client.get("/api/finance/transactions")
    assert listing.json()["total"] == 1


def test_create_transaction_api_conflict(client):
    """Cung registration_id nhung noi dung khac tra HTTP 409."""
    client.post(
        "/api/finance/transactions",
        json=VALID_PAYLOAD
    )

    other = dict(VALID_PAYLOAD)
    other["credits"] = 4
    other["tuition_amount"] = 2000000

    response = client.post(
        "/api/finance/transactions",
        json=other
    )

    assert response.status_code == 409

    body = response.json()
    assert body["status"] == "failed"
    assert body["failed_stage"] == "finance"
    assert body["error_code"] == "REGISTRATION_CONFLICT"
    assert body["message"]


def test_create_transaction_api_invalid_payload(client):
    """Du lieu khong hop le tra HTTP 422."""
    payload = dict(VALID_PAYLOAD)
    del payload["student_id"]

    response = client.post(
        "/api/finance/transactions",
        json=payload
    )

    assert response.status_code == 422

    body = response.json()
    assert body["status"] == "failed"
    assert body["failed_stage"] == "finance"
    assert body["error_code"] == "INVALID_FIELD_VALUE"


def test_create_transaction_api_bad_formula(client):
    """Cong thuc hoc phi sai tra HTTP 422."""
    payload = dict(VALID_PAYLOAD)
    payload["tuition_amount"] = 999

    response = client.post(
        "/api/finance/transactions",
        json=payload
    )

    assert response.status_code == 422

    body = response.json()
    assert body["error_code"] == "INVALID_FIELD_VALUE"


def test_create_transaction_api_extra_field(client):
    """Truong la ngoai FinanceMessage bi tu choi."""
    payload = dict(VALID_PAYLOAD)
    payload["student_name"] = "Nguyen Van A"

    response = client.post(
        "/api/finance/transactions",
        json=payload
    )

    assert response.status_code == 422


def test_list_transactions_api(client):
    """GET danh sach giao dich tra ve total va transactions."""
    client.post(
        "/api/finance/transactions",
        json=VALID_PAYLOAD
    )

    response = client.get("/api/finance/transactions")

    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["total"] == 1

    transaction = body["transactions"][0]
    assert transaction["registration_id"] == "REG001"
    assert transaction["tuition_amount"] == 1500000
    assert transaction["created_at"]


def test_api_error_response_has_four_fields(client):
    """Response loi chi co bon truong co ban."""
    response = client.post(
        "/api/finance/transactions",
        json={"registration_id": "REG001"}
    )

    body = response.json()

    assert set(body.keys()) == {
        "status",
        "failed_stage",
        "error_code",
        "message"
    }


def test_create_transaction_api_rejects_non_json_content_type(client):
    response = client.post(
        "/api/finance/transactions",
        content='{"registration_id":"REG001"}',
        headers={"Content-Type": "text/plain"}
    )

    assert response.status_code == 415
    assert response.json()["error_code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert len(response.json()) == 4


def test_create_transaction_api_rejects_malformed_json(client):
    response = client.post(
        "/api/finance/transactions",
        content="{bad json",
        headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 400
    assert response.json()["error_code"] == "INVALID_FORMAT"
    assert len(response.json()) == 4


@pytest.mark.parametrize(
    "field",
    ["credits", "price_per_credit", "tuition_amount"]
)
def test_create_transaction_api_rejects_sqlite_integer_overflow(
    client,
    field
):
    payload = dict(VALID_PAYLOAD)
    payload[field] = 2 ** 63

    response = client.post(
        "/api/finance/transactions",
        json=payload
    )

    assert response.status_code == 422
    assert response.json()["error_code"] == "INVALID_FIELD_VALUE"
    assert len(response.json()) == 4
