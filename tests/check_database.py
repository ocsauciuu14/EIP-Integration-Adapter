import sqlite3
from pathlib import Path
from contextlib import closing


BASE_DIR = Path(__file__).resolve().parent.parent

ADAPTER_DB = BASE_DIR / "database" / "adapter.db"

FINANCE_DB = BASE_DIR / "database" / "finance.db"


assert ADAPTER_DB.is_file()

assert FINANCE_DB.is_file()

print("PASS: Hai database ton tai")


# Kiem tra Adapter Database

with closing(sqlite3.connect(ADAPTER_DB)) as conn:

    cursor = conn.cursor()

    cursor.execute("""
        select *
        from tuition_rates
        order by course_id, semester
    """)

    rows = cursor.fetchall()

    print("\nDANH SACH DON GIA:")

    for row in rows:

        print(row)

    cursor.execute("""
        select price_per_credit
        from tuition_rates
        where course_id = ?
          and semester = ?
    """, ("INT1306", "2026-1"))

    rate = cursor.fetchone()

    assert rate == (500000,)

    print("PASS: Tra cuu don gia thanh cong")

    cursor.execute("""
        select price_per_credit
        from tuition_rates
        where course_id = ?
          and semester = ?
    """, ("UNKNOWN", "2026-1"))

    assert cursor.fetchone() is None

    print("PASS: Xu ly khong tim thay don gia")


# Kiem tra Finance Database

with closing(sqlite3.connect(FINANCE_DB)) as conn:

    cursor = conn.cursor()

    cursor.execute("""
        select count(*)
        from transactions
    """)

    total = cursor.fetchone()[0]

    print("\nSo giao dich Finance:", total)

    print("PASS: Bang transactions hoat dong")