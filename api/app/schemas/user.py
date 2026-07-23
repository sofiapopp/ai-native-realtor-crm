from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)

from app.models.enums import UserRole, UserStatus
from app.schemas.common import PaginationResponse


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole
    status: UserStatus = UserStatus.ACTIVE


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = Field(
        default=None,
        min_length=8,
        max_length=128,
    )
    role: UserRole | None = None
    status: UserStatus | None = None

    @model_validator(mode="after")
    def validate_not_empty(self) -> "UserUpdate":
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided"
            )

        return self


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: UserRole
    status: UserStatus
    created_at: datetime
    updated_at: datetime


class UserListResponse(BaseModel):
    items: list[UserResponse]
    pagination: PaginationResponse