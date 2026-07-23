from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ViewingStatus
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.inquiry import Inquiry
    from app.models.user import User


class Viewing(TimestampMixin, Base):
    __tablename__ = "viewings"

    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled', 'completed', 'cancelled', 'no_show')",
            name="ck_viewings_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    inquiry_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("inquiries.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    realtor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ViewingStatus.SCHEDULED.value,
        server_default=ViewingStatus.SCHEDULED.value,
        index=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    inquiry: Mapped[Inquiry] = relationship(
        back_populates="viewings",
    )

    realtor: Mapped[User] = relationship(
        back_populates="assigned_viewings",
        foreign_keys=[realtor_id],
    )