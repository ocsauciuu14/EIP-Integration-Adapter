from pydantic import ValidationError

from shared.contracts import TuitionRateRepository
from shared.errors import IntegrationError
from shared.schemas import CanonicalMessage, EnrichedMessage


def enrich(
    message: CanonicalMessage,
    repository: TuitionRateRepository,
) -> EnrichedMessage:
    """Bổ sung đơn giá tín chỉ và tính học phí cho thông điệp chuẩn."""
    rate = repository.find_rate(
        course_id=message.course_id,
        semester=message.semester,
    )

    if rate is None:
        raise IntegrationError(
            stage="content_enricher",
            code="RATE_NOT_FOUND",
            message=(
                f"Không tìm thấy đơn giá cho học phần '{message.course_id}' "
                f"trong học kỳ '{message.semester}'."
            ),
        )

    try:
        price_per_credit = rate["price_per_credit"]
        currency = rate["currency"]
    except (KeyError, TypeError) as exc:
        raise IntegrationError(
            stage="content_enricher",
            code="DATABASE_ERROR",
            message="Repository returned incomplete tuition rate data.",
        ) from exc

    if type(price_per_credit) is not int or price_per_credit <= 0:
        raise IntegrationError(
            stage="content_enricher",
            code="DATABASE_ERROR",
            message="Repository returned an invalid tuition rate.",
        )

    if type(currency) is not str or currency != "VND":
        raise IntegrationError(
            stage="content_enricher",
            code="DATABASE_ERROR",
            message="Repository returned an unsupported currency.",
        )

    try:
        tuition_amount = message.credits * price_per_credit
        return EnrichedMessage(
            **message.model_dump(),
            price_per_credit=price_per_credit,
            tuition_amount=tuition_amount,
            currency=currency,
        )
    except (ValidationError, TypeError, ValueError, OverflowError) as exc:
        raise IntegrationError(
            stage="content_enricher",
            code="DATABASE_ERROR",
            message="Repository returned invalid tuition rate data.",
        ) from exc
