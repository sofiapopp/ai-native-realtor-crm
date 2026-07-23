from datetime import datetime, timezone
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.common import PaginationResponse


ViewingStatusValue = Literal[
    "scheduled",
    "completed",
    "cancelled",
    "no_show",
]


class ViewingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inquiry_id: int = Field(gt=0)
    realtor_id: int = Field(gt=0)
    scheduled_at: datetime
    notes: str | None = Field(
        default=None,
        max_length=5000,
    )

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_at(
        cls,
        value: datetime,
    ) -> datetime:
        if value.tzinfo is None:
            raise ValueError(
                "scheduled_at must include timezone information"
            )

        if value <= datetime.now(timezone.utc):
            raise ValueError(
                "scheduled_at must be in the future"
            )

        return value


class ViewingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    realtor_id: int | None = Field(
        default=None,
        gt=0,
    )
    scheduled_at: datetime | None = None
    status: ViewingStatusValue | None = None
    notes: str | None = Field(
        default=None,
        max_length=5000,
    )

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_at(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is None:
            return value

        if value.tzinfo is None:
            raise ValueError(
                "scheduled_at must include timezone information"
            )

        if value <= datetime.now(timezone.utc):
            raise ValueError(
                "scheduled_at must be in the future"
            )

        return value

    @model_validator(mode="after")
    def validate_not_empty(self) -> "ViewingUpdate":
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided"
            )

        return self


class ViewingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    inquiry_id: int
    realtor_id: int
    scheduled_at: datetime
    status: ViewingStatusValue
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ViewingListResponse(BaseModel):
    items: list[ViewingResponse]
    pagination: PaginationResponse