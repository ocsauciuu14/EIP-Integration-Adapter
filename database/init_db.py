import sqlite3
from pathlib import Path
from contextlib import closing


BASE_DIR = Path(__file__).resolve().parent

ADAPTER_DB = BASE_DIR / "adapter.db"

FINANCE_DB = BASE_DIR / "finance.db"


def init_adapter_db():

    with closing(sqlite3.connect(ADAPTER_DB)) as conn:

        schema = (BASE_DIR / "init_adapter.sql").read_text(
            encoding="utf-8-sig"
        )

        seed = (BASE_DIR / "seed.sql").read_text(
            encoding="utf-8-sig"
        )

        conn.executescript(schema)

        conn.executescript(seed)

        conn.commit()

    print("PASS: Khoi tao adapter.db")


def init_finance_db():

    with closing(sqlite3.connect(FINANCE_DB)) as conn:

        schema = (BASE_DIR / "init_finance.sql").read_text(
            encoding="utf-8-sig"
        )

        conn.executescript(schema)

        conn.commit()

    print("PASS: Khoi tao finance.db")


if __name__ == "__main__":

    init_adapter_db()

    init_finance_db()

    print("Khoi tao co so du lieu thanh cong!")