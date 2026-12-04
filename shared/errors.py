from typing import Literal


FinanceDelivery = Literal[
    "not_sent",
    "rejected",
    "unknown"
]


class IntegrationError(Exception):

    def __init__(
        self,
        stage: str,
        code: str,
        message: str,
        *,
        finance_delivery: FinanceDelivery | None = None
    ):
        super().__init__(message)

        self.stage = stage
        self.code = code
        self.message = message
        self.finance_delivery = finance_delivery

    def to_dict(self):
        return {
            "status": "failed",
            "failed_stage": self.stage,
            "error_code": self.code,
            "message": self.message
        }