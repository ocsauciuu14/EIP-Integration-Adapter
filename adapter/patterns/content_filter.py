from pydantic import ValidationError

from shared.errors import IntegrationError
from shared.schemas import EnrichedMessage, FinanceMessage


def filter_message(message: EnrichedMessage) -> FinanceMessage:
    """Lọc thông điệp đã làm giàu, chỉ giữ lại các trường cần thiết cho Finance."""
    try:
        return FinanceMessage(
            registration_id=message.registration_id,
            student_id=message.student_id,
            course_id=message.course_id,
            credits=message.credits,
            semester=message.semester,
            price_per_credit=message.price_per_credit,
            tuition_amount=message.tuition_amount,
            currency=message.currency,
        )
    except (ValidationError, AttributeError, TypeError, ValueError) as exc:
        raise IntegrationError(
            stage="content_filter",
            code="FILTER_ERROR",
            message=f"Không thể lọc thông điệp sang định dạng FinanceMessage: {exc}",
        ) from exc
