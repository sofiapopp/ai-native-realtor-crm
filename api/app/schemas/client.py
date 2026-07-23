from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models.enums import ClientStatus
from app.schemas.common import PaginationResponse


class ClientCreate(BaseModel):
    first_name: str = Field(
        min_length=1,
        max_length=100,
    )
    last_name: str = Field(
        min_length=1,
        max_length=100,
    )
    phone: int = Field(
        gt=0,
    )
    email: EmailStr | None = None
    notes: str | None = None
    status: ClientStatus = ClientStatus.ACTIVE


class ClientUpdate(BaseModel):
    first_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    last_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    phone: int | None = Field(
        default=None,
        gt=0,
    )
    email: EmailStr | None = None
    notes: str | None = None
    status: ClientStatus | None = None

    @model_validator(mode="after")
    def validate_at_least_one_field(self) -> "ClientUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        return self


class ClientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    phone: int
    email: EmailStr | None
    notes: str | None
    status: ClientStatus
    created_at: datetime
    updated_at: datetime

class ClientListResponse(BaseModel):
    items: list[ClientResponse]
    pagination: PaginationResponse