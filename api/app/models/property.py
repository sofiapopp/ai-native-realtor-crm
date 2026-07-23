from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.inquiry import Inquiry


class Property(TimestampMixin, Base):
    __tablename__ = "properties"

    __table_args__ = (
        CheckConstraint(
            "property_type IN ('apartment', 'house', 'office', 'commercial')",
            name="ck_properties_property_type",
        ),
        CheckConstraint(
            "listing_type IN ('sale', 'rent')",
            name="ck_properties_listing_type",
        ),
        CheckConstraint(
            "status IN ('available', 'reserved', 'sold', 'rented', 'inactive')",
            name="ck_properties_status",
        ),
        CheckConstraint(
            "price > 0",
            name="ck_properties_price_positive",
        ),
        CheckConstraint(
            "area > 0",
            name="ck_properties_area_positive",
        ),
        CheckConstraint(
            "rooms IS NULL OR rooms > 0",
            name="ck_properties_rooms_positive",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    property_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    listing_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    street: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    building_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    apartment_number: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    area: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    rooms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    inquiries: Mapped[list[Inquiry]] = relationship(
        back_populates="property",
    )