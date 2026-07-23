from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import PaginationResponse


InquiryType = Literal[
    "question",
    "sale",
    "rent",
    "viewing_request",
]

InquiryStatusValue = Literal[
    "new",
    "in_progress",
    "viewing_scheduled",
    "closed",
    "cancelled",
]


class InquiryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: int = Field(gt=0)
    property_id: int = Field(gt=0)
    type: InquiryType
    message: str | None = Field(
        default=None,
        max_length=5000,
    )


class InquiryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: InquiryType | None = None
    status: InquiryStatusValue | None = None
    message: str | None = Field(
        default=None,
        max_length=5000,
    )

    @model_validator(mode="after")
    def validate_not_empty(self) -> "InquiryUpdate":
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided"
            )

        return self


class InquiryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    client_id: int
    property_id: int
    manager_id: int
    type: InquiryType
    status: InquiryStatusValue
    message: str | None
    created_at: datetime
    updated_at: datetime


class InquiryListResponse(BaseModel):
    items: list[InquiryResponse]
    pagination: PaginationResponse