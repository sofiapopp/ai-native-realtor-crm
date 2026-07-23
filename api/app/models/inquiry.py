from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import InquiryStatus
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.client import Client
    from app.models.property import Property
    from app.models.user import User
    from app.models.viewing import Viewing


class Inquiry(TimestampMixin, Base):
    __tablename__ = "inquiries"

    __table_args__ = (
        CheckConstraint(
            "type IN ('question', 'sale', 'rent', 'viewing_request')",
            name="ck_inquiries_type",
        ),
        CheckConstraint(
            """
            status IN (
                'new',
                'in_progress',
                'viewing_scheduled',
                'closed',
                'cancelled'
            )
            """,
            name="ck_inquiries_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    property_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("properties.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    manager_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=InquiryStatus.NEW.value,
        server_default=InquiryStatus.NEW.value,
        index=True,
    )

    message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    client: Mapped[Client] = relationship(
        back_populates="inquiries",
    )

    property: Mapped[Property] = relationship(
        back_populates="inquiries",
    )

    manager: Mapped[User] = relationship(
        back_populates="managed_inquiries",
        foreign_keys=[manager_id],
    )

    viewings: Mapped[list[Viewing]] = relationship(
        back_populates="inquiry",
    )