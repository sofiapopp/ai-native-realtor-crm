from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class UserDetailsCreate(BaseModel):
    first_name: str = Field(
        min_length=1,
        max_length=100,
    )
    last_name: str = Field(
        min_length=1,
        max_length=100,
    )
    phone: int = Field(gt=0)


class UserDetailsUpdate(BaseModel):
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

    @model_validator(mode="after")
    def validate_not_empty(self) -> "UserDetailsUpdate":
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided"
            )

        return self


class UserDetailsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    first_name: str
    last_name: str
    phone: int
    created_at: datetime
    updated_at: datetime