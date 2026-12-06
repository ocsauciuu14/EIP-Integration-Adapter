from contextlib import closing
from pathlib import Path
import sqlite3

import pytest


@pytest.fixture
def adapter_db_path(tmp_path: Path) -> Path:
    """Create an isolated Adapter database using the project schema and seed."""
    project_root = Path(__file__).resolve().parents[1]
    database_path = tmp_path / "adapter_test.db"

    with closing(sqlite3.connect(database_path)) as connection:
        connection.executescript(
            (project_root / "database" / "init_adapter.sql").read_text(
                encoding="utf-8-sig"
            )
        )
        connection.executescript(
            (project_root / "database" / "seed.sql").read_text(
                encoding="utf-8-sig"
            )
        )
        connection.commit()

    return database_path
