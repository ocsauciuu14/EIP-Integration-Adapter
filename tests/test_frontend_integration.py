from contextlib import closing, contextmanager, ExitStack
from multiprocessing import get_context
from pathlib import Path
import json
import socket
import sqlite3
import time

import httpx
import pytest
import uvicorn


ROOT = Path(__file__).resolve().parents[1]


def serve(app_name, listener):
    server = uvicorn.Server(uvicorn.Config(app_name, log_level="warning"))
    server.run(sockets=[listener])


@contextmanager
def live_service(app_name, health_path="/health"):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        process = get_context("spawn").Process(target=serve, args=(app_name, listener))
        process.start()
        try:
            deadline = time.monotonic() + 20
            with httpx.Client(base_url=url, trust_env=False) as client:
                while process.is_alive() and time.monotonic() < deadline:
                    try:
                        if client.get(health_path, timeout=0.5).is_success:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(0.05)
                else:
                    pytest.fail(f"{app_name} did not become ready")
            yield url
        finally:
            process.terminate()
            process.join()


def test_frontend_with_live_services(adapter_db_path, tmp_path, monkeypatch):
    finance_db = tmp_path / "finance.db"
    with closing(sqlite3.connect(finance_db)) as conn:
        conn.executescript((ROOT / "database/init_finance.sql").read_text("utf-8-sig"))
    monkeypatch.setenv("ADAPTER_DB_PATH", str(adapter_db_path))
    monkeypatch.setenv("FINANCE_DB_PATH", str(finance_db))
    with ExitStack() as services:
        finance_url = services.enter_context(live_service("finance.main:app"))
        monkeypatch.setenv("FINANCE_BASE_URL", finance_url)
        adapter_url = services.enter_context(live_service("adapter.main:app"))
        monkeypatch.setenv("ADAPTER_BASE_URL", adapter_url)
        frontend_url = services.enter_context(live_service("frontend.server:app", "/"))
        with httpx.Client(base_url=frontend_url, trust_env=False) as ui:
            check_pages_and_health(ui)
            check_registration_flow(ui)


def check_pages_and_health(ui):
    for path in ("/", "/index.html", "/integration.html", "/finance.html", "/test-cases.html"):
        page = ui.get(path)
        assert page.status_code == 200
        assert 'src="js/api.js"' in page.text
    for path in ("/js/api.js", "/js/config.js", "/css/styles.css"):
        assert ui.get(path).is_success
    for service in ("adapter", "finance"):
        assert ui.get(f"/{service}/health").json() == {"status": "ok", "service": service}
    assert ui.get("/server.py").status_code == 404


def check_registration_flow(ui):
    samples = ROOT / "samples/input"
    sources = [
        ("academic", "academic.json", "application/json"),
        ("portal", "portal.xml", "application/xml"),
        ("legacy", "legacy.csv", "text/csv"),
    ]
    for source, filename, content_type in sources:
        result = ui.post(
            f"/adapter/api/messages/{source}",
            headers={"Content-Type": content_type},
            content=(samples / filename).read_bytes(),
        )
        assert result.status_code == 200, result.text
        assert result.json()["status"] == "success"

    transactions = "/finance/api/finance/transactions"
    data = ui.get(transactions).json()
    assert data["total"] == 1
    assert data["transactions"][0]["tuition_amount"] == 1500000

    finance_message = json.loads((ROOT / "samples/expected/finance.json").read_bytes())
    duplicate = ui.post(transactions, json=finance_message)
    assert duplicate.status_code == 200
    assert duplicate.json()["transaction_id"] == data["transactions"][0]["transaction_id"]

    message = json.loads((samples / "academic.json").read_bytes())
    message["credit"] = 4
    conflict = ui.post("/adapter/api/messages/academic", json=message)
    assert conflict.status_code == 409
    assert conflict.json()["error_code"] == "REGISTRATION_CONFLICT"
    invalid = ui.post("/adapter/api/messages/academic", content=b"{}")
    assert invalid.status_code == 415
    assert invalid.json()["error_code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert ui.get(transactions).json() == data
