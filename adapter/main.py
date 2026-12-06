import json
import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from adapter.pipeline import process_message
from adapter.services.tuition_repository import SqliteTuitionRateRepository
from shared.contracts import TuitionRateRepository
from shared.errors import IntegrationError


_EXPECTED_CONTENT_TYPES = {
    "academic": "application/json",
    "portal": "application/xml",
    "legacy": "text/csv",
}
_HTTP_STATUS_BY_ERROR = {
    "UNSUPPORTED_SOURCE": 400,
    "INVALID_FORMAT": 400,
    "UNSUPPORTED_MEDIA_TYPE": 415,
    "MISSING_REQUIRED_FIELD": 422,
    "INVALID_FIELD_VALUE": 422,
    "RATE_NOT_FOUND": 422,
    "REGISTRATION_CONFLICT": 409,
    "FILTER_ERROR": 500,
    "INTERNAL_ERROR": 500,
    "FINANCE_REJECTED": 502,
    "DATABASE_ERROR": 503,
    "FINANCE_UNAVAILABLE": 503,
    "FINANCE_TIMEOUT": 504,
}
_FINANCE_DELIVERIES = {"not_sent", "rejected", "unknown", "accepted"}
logger = logging.getLogger(__name__)


def create_app(
    tuition_repository: TuitionRateRepository | None = None,
) -> FastAPI:
    app = FastAPI(title="EIP Integration Adapter")
    app.state.tuition_repository = (
        tuition_repository
        if tuition_repository is not None
        else SqliteTuitionRateRepository()
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "adapter"}

    @app.post("/api/messages/{source}")
    async def receive_message(source: str, request: Request) -> JSONResponse:
        if source not in _EXPECTED_CONTENT_TYPES:
            error = IntegrationError(
                stage="ingress",
                code="UNSUPPORTED_SOURCE",
                message=f"Unsupported message source: {source}",
                finance_delivery="not_sent",
            )
            return _error_response(error, {})

        actual_content_type = (
            request.headers.get("content-type", "")
            .split(";", maxsplit=1)[0]
            .strip()
            .lower()
        )
        if actual_content_type != _EXPECTED_CONTENT_TYPES[source]:
            error = IntegrationError(
                stage="ingress",
                code="UNSUPPORTED_MEDIA_TYPE",
                message=(
                    f"Source '{source}' requires Content-Type "
                    f"{_EXPECTED_CONTENT_TYPES[source]}."
                ),
                finance_delivery="not_sent",
            )
            return _error_response(error, {})

        try:
            raw_data = (await request.body()).decode("utf-8")
        except UnicodeDecodeError:
            error = IntegrationError(
                stage="ingress",
                code="INVALID_FORMAT",
                message="Request body must use UTF-8 encoding.",
                finance_delivery="not_sent",
            )
            return _error_response(error, {})

        repository = request.app.state.tuition_repository
        if repository is None:
            error = IntegrationError(
                stage="adapter",
                code="INTERNAL_ERROR",
                message="Tuition rate repository has not been configured.",
                finance_delivery="not_sent",
            )
            return _error_response(error, {})

        try:
            result = await run_in_threadpool(
                process_message,
                source,
                raw_data,
                repository,
            )
        except Exception:
            logger.exception("Unexpected exception escaped the integration pipeline")
            error = IntegrationError(
                stage="adapter",
                code="INTERNAL_ERROR",
                message="An unexpected error occurred in the adapter.",
                finance_delivery="unknown",
            )
            return _error_response(error, {})

        if not isinstance(result, dict):
            logger.error("Integration pipeline returned a non-dictionary result")
            error = IntegrationError(
                stage="adapter",
                code="INTERNAL_ERROR",
                message="An unexpected error occurred in the adapter.",
                finance_delivery="unknown",
            )
            return _error_response(error, {})

        if result.get("status") == "failed":
            status_code = _HTTP_STATUS_BY_ERROR.get(
                result.get("error_code"), 500
            )
            return _json_response(result, status_code)

        return _json_response(result, 200)

    return app


def _error_response(
    error: IntegrationError,
    stages: dict[str, Any],
) -> JSONResponse:
    response = error.to_dict()
    delivery = error.finance_delivery
    response["finance_delivery"] = (
        delivery
        if isinstance(delivery, str) and delivery in _FINANCE_DELIVERIES
        else "unknown"
    )
    response["stages"] = stages
    status_code = _HTTP_STATUS_BY_ERROR.get(error.code, 500)
    return _json_response(response, status_code)


def _json_response(
    content: dict[str, Any],
    status_code: int,
) -> JSONResponse:
    try:
        json.dumps(content, allow_nan=False)
        return JSONResponse(content=content, status_code=status_code)
    except (TypeError, ValueError, OverflowError, RecursionError):
        logger.exception("Adapter response could not be serialized as JSON")
        return _fallback_json_response(content)
    except UnicodeError:
        logger.exception("Adapter response contains text that is not valid UTF-8")
        return _fallback_json_response(content)


def _fallback_json_response(content: dict[str, Any]) -> JSONResponse:
    fallback = {
        "status": "failed",
        "failed_stage": "response",
        "error_code": "INTERNAL_ERROR",
        "message": "Adapter could not create a valid JSON response.",
        "finance_delivery": _finance_delivery_from_result(content),
        "stages": _serializable_stages(content.get("stages")),
    }
    try:
        return JSONResponse(content=fallback, status_code=500)
    except (TypeError, ValueError, OverflowError, RecursionError, UnicodeError):
        logger.exception("Adapter could not serialize its fallback response")
        fallback["stages"] = {}
        fallback["finance_delivery"] = "unknown"
        return JSONResponse(content=fallback, status_code=500)


def _finance_delivery_from_result(content: dict[str, Any]) -> str:
    delivery = content.get("finance_delivery")
    if isinstance(delivery, str) and delivery in _FINANCE_DELIVERIES:
        return delivery

    finance_response = content.get("finance_response")
    if (
        content.get("status") == "success"
        and isinstance(finance_response, dict)
        and finance_response.get("status") == "accepted"
    ):
        return "accepted"

    return "unknown"


def _serializable_stages(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}

    stages: dict[str, Any] = {}
    for stage_name, stage_value in value.items():
        try:
            JSONResponse(content={stage_name: stage_value})
        except (
            TypeError,
            ValueError,
            OverflowError,
            RecursionError,
            UnicodeError,
        ):
            logger.warning(
                "Omitting non-serializable response stage %r",
                stage_name,
            )
            continue
        stages[stage_name] = stage_value
    return stages


app = create_app()


if __name__ == "__main__":
    import uvicorn

    from shared.config import ADAPTER_HOST, ADAPTER_PORT

    uvicorn.run(app, host=ADAPTER_HOST, port=ADAPTER_PORT)
