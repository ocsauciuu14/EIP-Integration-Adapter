"""Finance System - FastAPI service luu giao dich hoc phi.

SV3 - Application Integration.

Endpoint theo API Contract:
- GET  /health
- POST /api/finance/transactions
- GET  /api/finance/transactions

Chay du lieu:
    uvicorn finance.main:app --port 8001
"""

import json
import logging

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from finance.repository import (
    FinanceRepository,
    FinanceRepositoryError,
    TransactionConflict
)
from shared.config import LOG_LEVEL
from shared.schemas import FinanceMessage


logger = logging.getLogger("finance")

SQLITE_INTEGER_MIN = -(2 ** 63)
SQLITE_INTEGER_MAX = (2 ** 63) - 1
SQLITE_INTEGER_FIELDS = (
    "credits",
    "price_per_credit",
    "tuition_amount",
)

app = FastAPI(
    title="Finance System",
    version="1.0.0",
    description=(
        "He thong Finance luu giao dich hoc phi. "
        "Giao tiep qua HTTP API theo API Contract."
    )
)


def get_repository() -> FinanceRepository:
    """Tao repository moi cho moi request."""
    return FinanceRepository()


def error_response(
    status_code: int,
    error_code: str,
    message: str
) -> JSONResponse:
    """Tra response loi theo mau bon truong co ban."""
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "failed",
            "failed_stage": "finance",
            "error_code": error_code,
            "message": message
        }
    )


def validate_message(
    body: Any
) -> FinanceMessage:
    """Kiem tra du lieu dau vao theo FinanceMessage.

    Raises:
        ValidationError: Du lieu khong hop le.
    """
    return FinanceMessage.model_validate(body)


def check_tuition_formula(
    message: FinanceMessage
) -> bool:
    """Kiem tra cong thuc hoc phi."""
    return (
        message.tuition_amount
        == message.credits * message.price_per_credit
    )


@app.get("/health")
async def health():
    """Kiem tra dich vu dang phan hoi HTTP."""
    return {
        "status": "ok",
        "service": "finance"
    }


@app.post("/api/finance/transactions")
async def create_transaction(request: Request):
    """Tiep nhan va ghi nhan giao dich hoc phi."""
    content_type = request.headers.get("content-type", "")
    media_type = content_type.split(";", 1)[0].strip().lower()

    if media_type != "application/json":
        return error_response(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            "Content-Type phai la application/json"
        )

    try:
        body = await request.json()

    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return error_response(
            400,
            "INVALID_FORMAT",
            "Request body khong phai JSON hop le"
        )

    # --- Kiem tra du lieu dau vao ---
    try:
        message = validate_message(body)

    except ValidationError:
        return error_response(
            422,
            "INVALID_FIELD_VALUE",
            "Du lieu FinanceMessage khong hop le"
        )

    if any(
        getattr(message, field) < SQLITE_INTEGER_MIN
        or getattr(message, field) > SQLITE_INTEGER_MAX
        for field in SQLITE_INTEGER_FIELDS
    ):
        return error_response(
            422,
            "INVALID_FIELD_VALUE",
            "Gia tri so vuot pham vi SQLite INTEGER"
        )

    if not check_tuition_formula(message):
        return error_response(
            422,
            "INVALID_FIELD_VALUE",
            "tuition_amount khong bang "
            "credits * price_per_credit"
        )

    # --- Ghi vao database ---
    repository = get_repository()

    try:
        transaction, existed = (
            repository.create_transaction(
                message.model_dump()
            )
        )

    except TransactionConflict:
        return error_response(
            409,
            "REGISTRATION_CONFLICT",
            "registration_id da ton tai voi noi dung khac"
        )

    except FinanceRepositoryError as e:
        logger.error("Loi database Finance khi ghi giao dich: %s", e)

        return error_response(
            503,
            "DATABASE_ERROR",
            "Finance tam thoi khong the ghi giao dich"
        )

    if existed:
        # Giao dich trung lap, cung noi dung.
        return JSONResponse(
            status_code=200,
            content={
                "status": "accepted",
                "transaction_id": (
                    transaction["transaction_id"]
                ),
                "registration_id": (
                    transaction["registration_id"]
                ),
                "tuition_amount": (
                    transaction["tuition_amount"]
                )
            }
        )

    return JSONResponse(
        status_code=201,
        content={
            "status": "accepted",
            "transaction_id": (
                transaction["transaction_id"]
            ),
            "registration_id": (
                transaction["registration_id"]
            ),
            "tuition_amount": (
                transaction["tuition_amount"]
            )
        }
    )


@app.get("/api/finance/transactions")
async def list_transactions():
    """Lay danh sach giao dich da ghi nhan."""
    repository = get_repository()

    try:
        transactions = repository.list_transactions()

    except FinanceRepositoryError as e:
        logger.error("Loi database Finance: %s", e)

        return error_response(
            503,
            "DATABASE_ERROR",
            "Finance tam thoi khong the doc danh sach giao dich"
        )

    return {
        "status": "success",
        "total": len(transactions),
        "transactions": transactions
    }


def main() -> None:
    """Chay Finance System bang Uvicorn."""
    import uvicorn

    from shared.config import FINANCE_HOST, FINANCE_PORT

    logging.basicConfig(
        level=LOG_LEVEL,
        format="%(asctime)s %(levelname)s "
               "%(name)s: %(message)s"
    )

    uvicorn.run(
        app,
        host=FINANCE_HOST,
        port=FINANCE_PORT
    )


if __name__ == "__main__":
    main()
