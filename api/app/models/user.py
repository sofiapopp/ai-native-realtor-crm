from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import UserRole, UserStatus
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.inquiry import Inquiry
    from app.models.user_details import UserDetails
    from app.models.viewing import Viewing


class User(TimestampMixin, Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('admin', 'manager', 'realtor')",
            name="ck_users_role",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive')",
            name="ck_users_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        index=True,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=UserStatus.ACTIVE.value,
        server_default=UserStatus.ACTIVE.value,
        index=True,
    )

    details: Mapped[UserDetails | None] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    managed_inquiries: Mapped[list[Inquiry]] = relationship(
        back_populates="manager",
        foreign_keys="Inquiry.manager_id",
    )

    assigned_viewings: Mapped[list[Viewing]] = relationship(
        back_populates="realtor",
        foreign_keys="Viewing.realtor_id",
    )