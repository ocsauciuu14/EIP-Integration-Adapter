import os

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# Integration Adapter

ADAPTER_HOST = os.getenv(
    "ADAPTER_HOST", "127.0.0.1"
)

ADAPTER_PORT = int(
    os.getenv("ADAPTER_PORT", "8000")
)


# Finance System

FINANCE_HOST = os.getenv(
    "FINANCE_HOST", "127.0.0.1"
)

FINANCE_PORT = int(
    os.getenv("FINANCE_PORT", "8001")
)


# Service URLs

ADAPTER_BASE_URL = os.getenv(
    "ADAPTER_BASE_URL",
    f"http://{ADAPTER_HOST}:{ADAPTER_PORT}"
).rstrip("/")

FINANCE_BASE_URL = os.getenv(
    "FINANCE_BASE_URL",
    f"http://{FINANCE_HOST}:{FINANCE_PORT}"
).rstrip("/")


# SQLite Database

ADAPTER_DB_PATH = (
    BASE_DIR / os.getenv(
        "ADAPTER_DB_PATH",
        "database/adapter.db"
    )
).resolve()

FINANCE_DB_PATH = (
    BASE_DIR / os.getenv(
        "FINANCE_DB_PATH",
        "database/finance.db"
    )
).resolve()


# HTTP Configuration

HTTP_TIMEOUT = float(
    os.getenv("HTTP_TIMEOUT", "5")
)


# Logging

LOG_LEVEL = os.getenv(
    "LOG_LEVEL", "INFO"
).upper()