from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BaseRegistration(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    registration_id: str = Field(min_length=1)
    student_id: str = Field(min_length=1)
    course_id: str = Field(min_length=1)

    credits: int = Field(gt=0, strict=True)

    semester: str = Field(
        pattern=r"^\d{4}-[12]$"
    )


class CanonicalMessage(BaseRegistration):

    student_name: str | None = None
    email: str | None = None


class EnrichedMessage(CanonicalMessage):

    price_per_credit: int = Field(gt=0, strict=True)

    tuition_amount: int = Field(gt=0, strict=True)

    currency: Literal["VND"]


class FinanceMessage(BaseRegistration):

    price_per_credit: int = Field(gt=0, strict=True)

    tuition_amount: int = Field(gt=0, strict=True)

    currency: Literal["VND"]