from contextlib import closing
from pathlib import Path
import sqlite3

from shared.config import ADAPTER_DB_PATH
from shared.contracts import TuitionRate, TuitionRateRepository
from shared.errors import IntegrationError


class SqliteTuitionRateRepository(TuitionRateRepository):
    """Kho lưu trữ truy vấn đơn giá tín chỉ từ cơ sở dữ liệu SQLite."""

    def __init__(self, db_path: Path | str = ADAPTER_DB_PATH) -> None:
        self.db_path = Path(db_path)

    def find_rate(
        self,
        course_id: str,
        semester: str,
    ) -> TuitionRate | None:
        if not self.db_path.is_file():
            raise IntegrationError(
                stage="content_enricher",
                code="DATABASE_ERROR",
                message=f"Không tìm thấy tệp cơ sở dữ liệu: {self.db_path}",
            )

        query = """
            SELECT price_per_credit, currency
            FROM tuition_rates
            WHERE course_id = ?
              AND semester = ?
        """

        try:
            with closing(sqlite3.connect(self.db_path)) as conn:
                with closing(conn.cursor()) as cursor:
                    cursor.execute(query, (course_id, semester))
                    row = cursor.fetchone()
        except sqlite3.Error as exc:
            raise IntegrationError(
                stage="content_enricher",
                code="DATABASE_ERROR",
                message=f"Lỗi truy vấn cơ sở dữ liệu đơn giá: {exc}",
            ) from exc

        if row is None:
            return None

        price_per_credit, currency = row
        if currency != "VND":
            raise IntegrationError(
                stage="content_enricher",
                code="DATABASE_ERROR",
                message=f"Đơn vị tiền tệ không hợp lệ trong cơ sở dữ liệu: {currency}",
            )

        return {
            "price_per_credit": int(price_per_credit),
            "currency": "VND",
        }
