from contextlib import closing
import logging
from pathlib import Path
import sqlite3

from shared.config import ADAPTER_DB_PATH
from shared.contracts import TuitionRate, TuitionRateRepository
from shared.errors import IntegrationError


logger = logging.getLogger(__name__)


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
            logger.error("Tuition database file is missing: %s", self.db_path)
            raise IntegrationError(
                stage="content_enricher",
                code="DATABASE_ERROR",
                message="Tuition database is unavailable.",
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
            logger.exception("SQLite error while querying tuition rates")
            raise IntegrationError(
                stage="content_enricher",
                code="DATABASE_ERROR",
                message="Could not query tuition rate data.",
            ) from exc

        if row is None:
            return None

        price_per_credit, currency = row
        if type(price_per_credit) is not int or price_per_credit <= 0:
            logger.error("Tuition database contains an invalid unit price")
            raise IntegrationError(
                stage="content_enricher",
                code="DATABASE_ERROR",
                message="Tuition database contains invalid rate data.",
            )

        if type(currency) is not str or currency != "VND":
            logger.error("Tuition database contains an unsupported currency")
            raise IntegrationError(
                stage="content_enricher",
                code="DATABASE_ERROR",
                message="Tuition database contains an unsupported currency.",
            )

        return {
            "price_per_credit": price_per_credit,
            "currency": "VND",
        }
