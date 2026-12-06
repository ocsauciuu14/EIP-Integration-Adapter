import logging
from typing import Any

from shared.contracts import TuitionRateRepository
from shared.errors import IntegrationError
from shared.schemas import CanonicalMessage, EnrichedMessage, FinanceMessage

from adapter.patterns.normalizer import normalize
from adapter.patterns.validator import validate


logger = logging.getLogger(__name__)


def enrich(
    message: CanonicalMessage,
    repository: TuitionRateRepository,
) -> EnrichedMessage:
    """Load SV2's Enricher when the integration pipeline is called."""
    from adapter.patterns.content_enricher import enrich as enrich_message

    return enrich_message(message, repository)


def filter_message(message: EnrichedMessage) -> FinanceMessage:
    """Load SV2's Content Filter when the integration pipeline is called."""
    from adapter.patterns.content_filter import filter_message as filter_data

    return filter_data(message)


def send_to_finance(message: FinanceMessage) -> dict[str, Any]:
    """Load SV3's Finance Client when the integration pipeline is called."""
    from adapter.services.finance_client import send_to_finance as send_message

    return send_message(message)


def _message_data(message: Any) -> dict[str, Any]:
    return message.model_dump()


def _success_response(
    source: str,
    stages: dict[str, Any],
    finance_response: dict[str, Any],
) -> dict[str, Any]:
    return {
        "status": "success",
        "source": source,
        "stages": stages,
        "finance_response": finance_response,
    }


def _error_response(
    error: IntegrationError,
    stages: dict[str, Any],
    *,
    finance_called: bool,
    finance_accepted: bool,
) -> dict[str, Any]:
    response = error.to_dict()
    if finance_accepted:
        finance_delivery = "accepted"
    elif not finance_called:
        finance_delivery = "not_sent"
    elif error.finance_delivery in {"not_sent", "rejected", "unknown"}:
        finance_delivery = error.finance_delivery
    else:
        finance_delivery = "unknown"

    response["finance_delivery"] = finance_delivery
    response["stages"] = stages
    return response


def process_message(
    source: str,
    raw_data: str,
    tuition_repository: TuitionRateRepository,
) -> dict[str, Any]:
    """Run a message through normalization, validation, and integrations."""
    stages: dict[str, Any] = {"raw_input": raw_data}
    current_stage = "normalizer"
    finance_called = False
    finance_accepted = False

    try:
        normalized = normalize(source, raw_data)
        stages["normalized"] = normalized

        current_stage = "validation"
        validated = validate(normalized)
        stages["validated"] = _message_data(validated)

        current_stage = "content_enricher"
        enriched = enrich(validated, tuition_repository)
        stages["enriched"] = _message_data(enriched)

        current_stage = "content_filter"
        filtered = filter_message(enriched)
        stages["filtered"] = _message_data(filtered)

        current_stage = "finance"
        finance_called = True
        finance_response = send_to_finance(filtered)
        finance_accepted = True
        current_stage = "response"

        return _success_response(source, stages, finance_response)
    except IntegrationError as exc:
        return _error_response(
            exc,
            stages,
            finance_called=finance_called,
            finance_accepted=finance_accepted,
        )
    except Exception:
        logger.exception(
            "Unexpected pipeline failure during stage %s",
            current_stage,
        )
        error = IntegrationError(
            stage=current_stage,
            code="INTERNAL_ERROR",
            message="An unexpected error occurred while processing the message.",
        )
        return _error_response(
            error,
            stages,
            finance_called=finance_called,
            finance_accepted=finance_accepted,
        )
