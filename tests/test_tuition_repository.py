from contextlib import closing
from pathlib import Path
import sqlite3

import pytest

from adapter.services.tuition_repository import SqliteTuitionRateRepository
from shared.errors import IntegrationError


def test_find_rate_success(adapter_db_path: Path) -> None:
    """Kiểm tra tra cứu đơn giá hợp lệ từ database thử nghiệm riêng."""
    repo = SqliteTuitionRateRepository(db_path=adapter_db_path)

    rate_sem_1 = repo.find_rate("INT1306", "2026-1")
    rate_sem_2 = repo.find_rate("INT1306", "2026-2")

    assert rate_sem_1 == {"price_per_credit": 500000, "currency": "VND"}
    assert rate_sem_2 == {"price_per_credit": 520000, "currency": "VND"}


def test_find_rate_not_found(adapter_db_path: Path) -> None:
    """Kiểm tra trả về None khi mã học phần hoặc học kỳ không tồn tại."""
    repo = SqliteTuitionRateRepository(db_path=adapter_db_path)

    assert repo.find_rate("UNKNOWN", "2026-1") is None
    assert repo.find_rate("INT1306", "2025-1") is None


def test_find_rate_with_isolated_temp_db(tmp_path: Path) -> None:
    """Kiểm tra truy vấn trên database thử nghiệm riêng, không ảnh hưởng adapter.db."""
    temp_db = tmp_path / "test_adapter.db"
    with closing(sqlite3.connect(temp_db)) as conn:
        conn.execute(
            """
            CREATE TABLE tuition_rates (
                course_id TEXT NOT NULL,
                semester TEXT NOT NULL,
                price_per_credit INTEGER NOT NULL,
                currency TEXT NOT NULL,
                PRIMARY KEY (course_id, semester)
            )
            """
        )
        conn.execute(
            "INSERT INTO tuition_rates VALUES (?, ?, ?, ?)",
            ("TEST101", "2026-1", 750000, "VND"),
        )
        conn.commit()

    repo = SqliteTuitionRateRepository(db_path=temp_db)
    assert repo.find_rate("TEST101", "2026-1") == {
        "price_per_credit": 750000,
        "currency": "VND",
    }
    assert repo.find_rate("INT1306", "2026-1") is None


def test_find_rate_missing_database_file(tmp_path: Path) -> None:
    """Kiểm tra ném IntegrationError(DATABASE_ERROR) khi tệp DB không tồn tại."""
    missing_db = tmp_path / "missing.db"
    repo = SqliteTuitionRateRepository(db_path=missing_db)

    with pytest.raises(IntegrationError) as exc_info:
        repo.find_rate("INT1306", "2026-1")

    err = exc_info.value
    assert err.stage == "content_enricher"
    assert err.code == "DATABASE_ERROR"
    assert err.finance_delivery is None


def test_find_rate_broken_schema_raises_database_error(tmp_path: Path) -> None:
    """Kiểm tra ném IntegrationError(DATABASE_ERROR) khi lỗi truy vấn SQLite."""
    broken_db = tmp_path / "broken.db"
    with closing(sqlite3.connect(broken_db)) as conn:
        conn.execute("CREATE TABLE other_table (id INTEGER PRIMARY KEY)")
        conn.commit()

    repo = SqliteTuitionRateRepository(db_path=broken_db)

    with pytest.raises(IntegrationError) as exc_info:
        repo.find_rate("INT1306", "2026-1")

    err = exc_info.value
    assert err.stage == "content_enricher"
    assert err.code == "DATABASE_ERROR"
    assert err.finance_delivery is None
    assert str(broken_db) not in err.message
    assert "no such table" not in err.message.lower()


@pytest.mark.parametrize("invalid_price", [0, -1, 1.75, "invalid", None])
def test_find_rate_rejects_invalid_database_price(
    tmp_path: Path,
    invalid_price: object,
) -> None:
    database_path = tmp_path / "invalid_rate.db"
    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute(
            "CREATE TABLE tuition_rates "
            "(course_id TEXT, semester TEXT, price_per_credit, currency)"
        )
        connection.execute(
            "INSERT INTO tuition_rates VALUES (?, ?, ?, ?)",
            ("TEST101", "2026-1", invalid_price, "VND"),
        )
        connection.commit()

    repository = SqliteTuitionRateRepository(db_path=database_path)
    with pytest.raises(IntegrationError) as exc_info:
        repository.find_rate("TEST101", "2026-1")

    assert exc_info.value.code == "DATABASE_ERROR"
    assert "invalid" in exc_info.value.message.lower()


def test_find_rate_rejects_invalid_database_currency(tmp_path: Path) -> None:
    database_path = tmp_path / "invalid_currency.db"
    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute(
            "CREATE TABLE tuition_rates "
            "(course_id TEXT, semester TEXT, price_per_credit, currency)"
        )
        connection.execute(
            "INSERT INTO tuition_rates VALUES (?, ?, ?, ?)",
            ("TEST101", "2026-1", 500000, "USD"),
        )
        connection.commit()

    repository = SqliteTuitionRateRepository(db_path=database_path)
    with pytest.raises(IntegrationError) as exc_info:
        repository.find_rate("TEST101", "2026-1")

    assert exc_info.value.code == "DATABASE_ERROR"
    assert "USD" not in exc_info.value.message
