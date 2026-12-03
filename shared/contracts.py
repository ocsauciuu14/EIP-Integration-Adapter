from typing import Protocol, TypedDict, Literal


class TuitionRate(TypedDict):

    price_per_credit: int
    currency: Literal["VND"]


class TuitionRateRepository(Protocol):

    def find_rate(
        self,
        course_id: str,
        semester: str
    ) -> TuitionRate | None:
        ...