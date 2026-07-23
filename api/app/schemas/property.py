from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import (
    ListingType,
    PropertyStatus,
    PropertyType,
)
from app.schemas.common import PaginationResponse


class PropertyCreate(BaseModel):
    title: str = Field(
        min_length=1,
        max_length=255,
    )

    property_type: PropertyType
    listing_type: ListingType

    city: str = Field(
        min_length=1,
        max_length=100,
    )

    street: str = Field(
        min_length=1,
        max_length=150,
    )

    building_number: str = Field(
        min_length=1,
        max_length=20,
    )

    apartment_number: str | None = Field(
        default=None,
        max_length=20,
    )

    price: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    area: Decimal = Field(
        gt=0,
        max_digits=8,
        decimal_places=2,
    )

    rooms: int | None = Field(
        default=None,
        gt=0,
    )

    status: PropertyStatus = PropertyStatus.AVAILABLE

    description: str | None = None


class PropertyUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    property_type: PropertyType | None = None
    listing_type: ListingType | None = None

    city: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    street: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )

    building_number: str | None = Field(
        default=None,
        min_length=1,
        max_length=20,
    )

    apartment_number: str | None = Field(
        default=None,
        max_length=20,
    )

    price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    area: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=8,
        decimal_places=2,
    )

    rooms: int | None = Field(
        default=None,
        gt=0,
    )

    status: PropertyStatus | None = None
    description: str | None = None

    @model_validator(mode="after")
    def validate_at_least_one_field(
        self,
    ) -> "PropertyUpdate":
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided"
            )

        return self


class PropertyResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    title: str
    property_type: PropertyType
    listing_type: ListingType
    city: str
    street: str
    building_number: str
    apartment_number: str | None
    price: Decimal
    area: Decimal
    rooms: int | None
    status: PropertyStatus
    description: str | None
    created_at: datetime
    updated_at: datetime


class PropertyListResponse(BaseModel):
    items: list[PropertyResponse]
    pagination: PaginationResponse