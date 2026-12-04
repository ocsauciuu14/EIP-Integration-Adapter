import sys
import sqlite3

import fastapi
import uvicorn
import pydantic
import httpx
import pytest
import dotenv
import defusedxml

from shared.config import (
    ADAPTER_BASE_URL,
    FINANCE_BASE_URL,
    ADAPTER_DB_PATH,
    FINANCE_DB_PATH,
    HTTP_TIMEOUT
)


print("=== KIEM TRA MOI TRUONG ===")

print("Python:", sys.version.split()[0])
print("SQLite:", sqlite3.sqlite_version)
print("FastAPI:", fastapi.__version__)
print("Uvicorn:", uvicorn.__version__)
print("Pydantic:", pydantic.__version__)
print("HTTPX:", httpx.__version__)
print("Pytest:", pytest.__version__)

print("\n=== KIEM TRA CAU HINH ===")

print("Adapter URL:", ADAPTER_BASE_URL)
print("Finance URL:", FINANCE_BASE_URL)

print("Adapter DB:", ADAPTER_DB_PATH)
print("Finance DB:", FINANCE_DB_PATH)

print("HTTP Timeout:", HTTP_TIMEOUT)

assert sys.version_info[:2] == (3, 12)

assert ADAPTER_DB_PATH.is_file()

assert FINANCE_DB_PATH.is_file()

assert ADAPTER_DB_PATH != FINANCE_DB_PATH

assert HTTP_TIMEOUT > 0

print("\nPASS: Phien ban Python")

print("PASS: Thu vien Python")

print("PASS: Cau hinh dung chung")

print("PASS: Hai database ton tai")

print("\nMOI TRUONG LAP TRINH SAN SANG")