from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from adapter.pipeline import process_message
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


def create_app(
    tuition_repository: TuitionRateRepository | None = None,
) -> FastAPI:
    app = FastAPI(title="EIP Integration Adapter")
    app.state.tuition_repository = tuition_repository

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
            result = process_message(source, raw_data, repository)
        except Exception:
            error = IntegrationError(
                stage="adapter",
                code="INTERNAL_ERROR",
                message="An unexpected error occurred in the adapter.",
                finance_delivery="not_sent",
            )
            return _error_response(error, {})

        if result.get("status") == "failed":
            status_code = _HTTP_STATUS_BY_ERROR.get(
                result.get("error_code"), 500
            )
            return JSONResponse(content=result, status_code=status_code)

        return JSONResponse(content=result, status_code=200)

    return app


def _error_response(
    error: IntegrationError,
    stages: dict[str, Any],
) -> JSONResponse:
    response = error.to_dict()
    response["finance_delivery"] = error.finance_delivery or "not_sent"
    response["stages"] = stages
    status_code = _HTTP_STATUS_BY_ERROR.get(error.code, 500)
    return JSONResponse(content=response, status_code=status_code)


app = create_app()


if __name__ == "__main__":
    import uvicorn

    from shared.config import ADAPTER_HOST, ADAPTER_PORT

    uvicorn.run(app, host=ADAPTER_HOST, port=ADAPTER_PORT)
