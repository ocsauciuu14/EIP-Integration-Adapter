"""Serve the local UI and forward its HTTP calls to Adapter and Finance."""

from pathlib import Path
from urllib.parse import quote

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from shared.config import ADAPTER_BASE_URL, FINANCE_BASE_URL, HTTP_TIMEOUT


FRONTEND_DIR = Path(__file__).resolve().parent
PAGES = {"index.html", "integration.html", "finance.html", "test-cases.html"}
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
for directory in ("css", "js"):
    app.mount(f"/{directory}", StaticFiles(directory=FRONTEND_DIR / directory))


async def forward(request: Request, url: str, timeout: float = HTTP_TIMEOUT) -> Response:
    headers = {}
    if "content-type" in request.headers:
        headers["content-type"] = request.headers["content-type"]
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            result = await client.request(
                request.method, url, headers=headers, content=await request.body()
            )
    except httpx.RequestError as error:
        timed_out = isinstance(error, httpx.TimeoutException)
        return JSONResponse(
            status_code=504 if timed_out else 502,
            content={
                "status": "failed",
                "failed_stage": "frontend",
                "error_code": "GATEWAY_TIMEOUT" if timed_out else "GATEWAY_ERROR",
                "message": "Giao diện chưa nhận được phản hồi từ dịch vụ.",
                "finance_delivery": "unknown",
            },
        )
    return Response(
        content=result.content,
        status_code=result.status_code,
        media_type=result.headers.get("content-type"),
    )


@app.get("/adapter/health")
async def adapter_health(request: Request) -> Response:
    return await forward(request, f"{ADAPTER_BASE_URL}/health")


@app.get("/finance/health")
async def finance_health(request: Request) -> Response:
    return await forward(request, f"{FINANCE_BASE_URL}/health")


@app.post("/adapter/api/messages/{source}")
async def adapter_message(source: str, request: Request) -> Response:
    # Allow Adapter time to return its own Finance timeout response.
    url = f"{ADAPTER_BASE_URL}/api/messages/{quote(source, safe='')}"
    return await forward(request, url, timeout=2 * HTTP_TIMEOUT)


@app.api_route("/finance/api/finance/transactions", methods=["GET", "POST"])
async def finance_transactions(request: Request) -> Response:
    return await forward(request, f"{FINANCE_BASE_URL}/api/finance/transactions")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/{page}")
async def page_file(page: str) -> FileResponse:
    if page not in PAGES:
        raise HTTPException(status_code=404)
    return FileResponse(FRONTEND_DIR / page)
