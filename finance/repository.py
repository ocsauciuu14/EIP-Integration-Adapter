"""Finance Repository - truy van va ghi giao dich hoc phi.

SV3 - Application Integration.

Lop nay chi xu ly du lieu. Moi nguon loi trai ve
voi nham de phan biet:
- Giao dich khong ton tai.
- Loi truy van co so du lieu.

Khong dung cac ham nghiep vu cua Finance tu Adapter.
"""

import sqlite3

from contextlib import closing
from pathlib import Path
from typing import Any

from shared.config import FINANCE_DB_PATH


BASE_DIR = Path(__file__).resolve().parent.parent


class FinanceRepositoryError(Exception):
    """Loi khi truy van co so du lieu Finance that bai."""


class TransactionConflict(Exception):
    """registration_id da ton tai nhung noi dung khac."""

    def __init__(self, existing: dict[str, Any]):
        super().__init__(
            "registration_id da ton tai "
            "voi thong tin khac"
        )

        self.existing = existing


class FinanceRepository:
    """Truy van va ghi vao bang transactions."""

    def __init__(
        self,
        db_path: Path | str = FINANCE_DB_PATH
    ):
        self.db_path = Path(db_path)

    # ---------- Ket noi ----------

    def _connect(self) -> sqlite3.Connection:
        """Mo ket noi SQLite toi database Finance."""
        try:
            conn = sqlite3.connect(
                self.db_path,
                timeout=5
            )

        except sqlite3.Error as e:
            raise FinanceRepositoryError(
                f"Khong ket noi duoc database "
                f"Finance: {e}"
            ) from e

        conn.row_factory = sqlite3.Row

        return conn

    # ---------- Ghi ----------

    def create_transaction(
        self,
        message: dict[str, Any]
    ) -> tuple[dict[str, Any], bool]:
        """Ghi giao dic hoc phi moi.

        Args:
            message: Du lieu FinanceMessage da chuan hoa
                thanh dictionary.

        Returns:
            Tuple (giao_dich, da_ton_tai).
            - Giao dic moi: (du_lieu, False).
            - Giao dich trung lap, cung noi dung:
              (giao_dich_cu, True).

        Raises:
            TransactionConflict: registration_id da ton tai
                nhung noi dung khac.
            FinanceRepositoryError: Loi truy van database.
        """
        conn = self._connect()

        try:
            # Lock out competing writers before checking uniqueness.
            conn.execute("BEGIN IMMEDIATE")

            existing = self._find_by_registration_id(
                conn,
                message["registration_id"]
            )

            if existing is not None:
                if self._same_content(existing, message):
                    conn.commit()
                    return existing, True

                raise TransactionConflict(existing)

            cursor = conn.execute(
                """
                insert into transactions (
                    registration_id,
                    student_id,
                    course_id,
                    credits,
                    semester,
                    price_per_credit,
                    tuition_amount,
                    currency
                )
                values (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message["registration_id"],
                    message["student_id"],
                    message["course_id"],
                    message["credits"],
                    message["semester"],
                    message["price_per_credit"],
                    message["tuition_amount"],
                    message["currency"]
                )
            )

            transaction_id = cursor.lastrowid

            created = self._find_by_id(
                conn,
                transaction_id
            )

            if created is None:
                raise FinanceRepositoryError(
                    "Khong doc lai duoc giao dich "
                    "vua tao moi"
                )

            conn.commit()
            return created, False

        except TransactionConflict:
            conn.rollback()
            raise

        except sqlite3.IntegrityError as e:
            conn.rollback()

            raise FinanceRepositoryError(
                f"Database Finance tu choi giao dich: {e}"
            ) from e

        except sqlite3.Error as e:
            conn.rollback()

            raise FinanceRepositoryError(
                f"Loi khi ghi giao dich Finance: {e}"
            ) from e

        finally:
            conn.close()

    # ---------- Doc ----------

    def list_transactions(self) -> list[dict[str, Any]]:
        """Lay danh sach tat ca giao dich, moi nhat truoc."""
        conn = self._connect()

        try:
            rows = conn.execute(
                """
                select * from transactions
                order by transaction_id desc
                """
            ).fetchall()

            return [self._to_dict(row) for row in rows]

        except sqlite3.Error as e:
            raise FinanceRepositoryError(
                f"Loi khi doc danh sach giao dich: {e}"
            ) from e

        finally:
            conn.close()

    def find_transaction(
        self,
        registration_id: str
    ) -> dict[str, Any] | None:
        """Tim giao dich theo registration_id.

        Returns:
            Dictionary giao dich, hoac None neu khong ton tai.
        """
        conn = self._connect()

        try:
            row = self._find_by_registration_id(
                conn,
                registration_id
            )

            if row is None:
                return None

            return self._to_dict(row)

        except sqlite3.Error as e:
            raise FinanceRepositoryError(
                f"Loi khi tra cuu giao dich: {e}"
            ) from e

        finally:
            conn.close()

    # ---------- Helper noi bo ----------

    @staticmethod
    def _find_by_registration_id(
        conn: sqlite3.Connection,
        registration_id: str
    ) -> dict[str, Any] | None:
        row = conn.execute(
            """
            select * from transactions
            where registration_id = ?
            """,
            (registration_id,)
        ).fetchone()

        if row is None:
            return None

        return FinanceRepository._to_dict(row)

    @staticmethod
    def _find_by_id(
        conn: sqlite3.Connection,
        transaction_id: int
    ) -> dict[str, Any] | None:
        row = conn.execute(
            """
            select * from transactions
            where transaction_id = ?
            """,
            (transaction_id,)
        ).fetchone()

        if row is None:
            return None

        return FinanceRepository._to_dict(row)

    @staticmethod
    def _to_dict(row: sqlite3.Row) -> dict[str, Any]:
        """Chuyen dong SQLite thanh dictionary."""
        return {
            "transaction_id": row["transaction_id"],
            "registration_id": row["registration_id"],
            "student_id": row["student_id"],
            "course_id": row["course_id"],
            "credits": row["credits"],
            "semester": row["semester"],
            "price_per_credit": row["price_per_credit"],
            "tuition_amount": row["tuition_amount"],
            "currency": row["currency"],
            "created_at": row["created_at"]
        }

    @staticmethod
    def _same_content(
        existing: dict[str, Any],
        message: dict[str, Any]
    ) -> bool:
        """Kiem tra hai noi dung giao dich co giong nhau."""
        fields = (
            "registration_id",
            "student_id",
            "course_id",
            "credits",
            "semester",
            "price_per_credit",
            "tuition_amount",
            "currency"
        )

        return all(
            existing[field] == message[field]
            for field in fields
        )


def get_repository() -> FinanceRepository:
    """Tao repository theo duong dan database trong cau hinh."""
    return FinanceRepository(FINANCE_DB_PATH)


__all__ = [
    "FinanceRepository",
    "FinanceRepositoryError",
    "TransactionConflict",
    "get_repository",
    "BASE_DIR",
]
