"""Finance Client - gui thong diep sang Finance System qua HTTP.

SV3 - Application Integration.

Quy dinh theo contracts/data_contract.md muc 12.2:
- Chi xac nhan thanh cong khi HTTP 200/201, response co
  status = accepted, transaction_id hop le, registration_id
  va tuition_amount khop thong diep da gui.
- Error luon co stage = "finance" va kem theo
  finance_delivery phu hop.

Khong tu dong retry request.
Khong goi truc tiep ham nghiep vu noi bo cua Finance.
"""

import logging

from typing import Any

import httpx

from shared.config import (
    FINANCE_BASE_URL,
    HTTP_TIMEOUT
)
from shared.errors import IntegrationError
from shared.schemas import FinanceMessage


logger = logging.getLogger("finance_client")

TRANSACTIONS_ENDPOINT = "/api/finance/transactions"


class FinanceClient:
    """Client HTTP gui thong diep hoc phi sang Finance."""

    def __init__(
        self,
        base_url: str = FINANCE_BASE_URL,
        timeout: float = HTTP_TIMEOUT
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def send_to_finance(
        self,
        message: FinanceMessage | dict[str, Any]
    ) -> dict[str, Any]:
        """Gui thong diep sang Finance.

        Args:
            message: FinanceMessage hoac dictionary tuong duong.

        Returns:
            Dictionary phan hoi cua Finance khi thanh cong.

        Raises:
            IntegrationError: moi truong hop that bai.
        """
        payload = self._to_payload(message)

        url = f"{self.base_url}{TRANSACTIONS_ENDPOINT}"

        try:
            with httpx.Client(
                timeout=self.timeout
            ) as client:
                response = client.post(
                    url,
                    json=payload,
                    headers={
                        "Content-Type": "application/json"
                    }
                )

        except httpx.ConnectError as e:
            # Request chua chắc chắn gui duoc toi Finance.
            raise IntegrationError(
                "finance",
                "FINANCE_UNAVAILABLE",
                f"Khong ket noi duoc Finance tai {url}: {e}",
                finance_delivery="not_sent"
            ) from e

        except httpx.TimeoutException as e:
            # Da co the gui request, khong xac dinh
            # duoc Finance da ghi nhan hay chua.
            raise IntegrationError(
                "finance",
                "FINANCE_TIMEOUT",
                f"Finance khong phan hoi trong "
                f"{self.timeout} giay: {e}",
                finance_delivery="unknown"
            ) from e

        except httpx.HTTPError as e:
            raise IntegrationError(
                "finance",
                "FINANCE_UNAVAILABLE",
                f"Loi HTTP khi gui toi Finance: {e}",
                finance_delivery="unknown"
            ) from e

        return self._handle_response(response, payload)

    # ---------- Xu ly response ----------

    def _handle_response(
        self,
        response: httpx.Response,
        payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Kiem tra phan hoi cua Finance va quyet dinh ket qua."""
        body = self._parse_body(response)

        error_code = self._confirmed_error_code(
            response.status_code,
            body
        )

        if error_code == "REGISTRATION_CONFLICT":
            raise IntegrationError(
                "finance",
                "REGISTRATION_CONFLICT",
                self._message_of(
                    body,
                    "registration_id da ton tai "
                    "voi thong tin khac"
                ),
                finance_delivery="rejected"
            )

        if error_code == "INVALID_FIELD_VALUE":
            raise IntegrationError(
                "finance",
                "FINANCE_REJECTED",
                self._message_of(
                    body,
                    "Finance tu choi du lieu thong diep"
                ),
                finance_delivery="rejected"
            )

        if error_code == "DATABASE_ERROR":
            raise IntegrationError(
                "finance",
                "FINANCE_REJECTED",
                self._message_of(
                    body,
                    "Finance khong ghi duoc giao dich"
                ),
                finance_delivery="rejected"
            )

        if error_code in {"INVALID_FORMAT", "UNSUPPORTED_MEDIA_TYPE"}:
            raise IntegrationError(
                "finance",
                "FINANCE_REJECTED",
                self._message_of(
                    body,
                    "Finance rejected the request format or media type"
                ),
                finance_delivery="rejected"
            )

        if not self._is_accepted(response, body, payload):
            raise IntegrationError(
                "finance",
                "FINANCE_REJECTED",
                self._message_of(
                    body,
                    f"Phan hoi khong hop le tu Finance "
                    f"(HTTP {response.status_code})"
                ),
                finance_delivery="unknown"
            )

        return body

    @staticmethod
    def _confirmed_error_code(
        status_code: int,
        body: Any
    ) -> str | None:
        """Return a contract-confirmed Finance rejection code."""
        if not isinstance(body, dict):
            return None

        if (
            body.get("status") != "failed"
            or body.get("failed_stage") != "finance"
            or not isinstance(body.get("message"), str)
            or not body["message"].strip()
        ):
            return None

        error_code = body.get("error_code")
        expected = {
            400: "INVALID_FORMAT",
            409: "REGISTRATION_CONFLICT",
            422: "INVALID_FIELD_VALUE",
            415: "UNSUPPORTED_MEDIA_TYPE",
            503: "DATABASE_ERROR",
        }.get(status_code)

        if expected is not None and error_code == expected:
            return expected

        return None

    def _is_accepted(
        self,
        response: httpx.Response,
        body: Any,
        payload: dict[str, Any]
    ) -> bool:
        """Kiem tra Finance da xac nhan ghi nhan giao dich."""
        if response.status_code not in (200, 201):
            return False

        if not isinstance(body, dict):
            return False

        if body.get("status") != "accepted":
            return False

        transaction_id = body.get("transaction_id")

        if (
            not isinstance(transaction_id, int)
            or isinstance(transaction_id, bool)
            or transaction_id <= 0
        ):
            return False

        if body.get("registration_id") != payload[
            "registration_id"
        ]:
            return False

        tuition_amount = body.get("tuition_amount")
        if (
            not isinstance(tuition_amount, int)
            or isinstance(tuition_amount, bool)
            or tuition_amount != payload["tuition_amount"]
        ):
            return False

        return True

    # ---------- Helper ----------

    @staticmethod
    def _parse_body(
        response: httpx.Response
    ) -> Any:
        """Lay noi dung JSON tu response, khong parse thi tra chuoi."""
        try:
            return response.json()

        except ValueError:
            return response.text

    @staticmethod
    def _message_of(
        body: Any,
        default: str
    ) -> str:
        """Lay truong message tu response, khong co thi dung mac dinh."""
        if isinstance(body, dict):
            message = body.get("message")

            if isinstance(message, str) and message:
                return message

        return default

    @staticmethod
    def _to_payload(
        message: FinanceMessage | dict[str, Any]
    ) -> dict[str, Any]:
        """Chuyen thong diep thanh dictionary de gui di."""
        if isinstance(message, FinanceMessage):
            return message.model_dump()

        return dict(message)


def get_client() -> FinanceClient:
    """Tao Finance Client theo cau hinh dung chung."""
    return FinanceClient(
        FINANCE_BASE_URL,
        HTTP_TIMEOUT
    )


def send_to_finance(
    message: FinanceMessage
) -> dict[str, Any]:
    """Send a FinanceMessage through the configured Finance client."""
    return get_client().send_to_finance(message)


__all__ = [
    "FinanceClient",
    "get_client",
    "send_to_finance",
    "TRANSACTIONS_ENDPOINT",
]
