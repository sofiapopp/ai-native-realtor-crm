from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser, require_roles
from app.core.security import hash_password
from app.db.dependencies import get_db
from app.models.enums import UserRole, UserStatus
from app.models.user import User
from app.schemas.user import (
    UserCreate,
    UserListResponse,
    UserResponse,
    UserUpdate,
)
router = APIRouter(
    prefix="/users",
    tags=["users"],
)

DbSession = Annotated[Session, Depends(get_db)]

@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles(UserRole.ADMIN)),
    ],
)
def create_user(
    user_data: UserCreate,
    db: DbSession,
) -> User:
    normalized_email = str(user_data.email).strip().lower()

    existing_user = db.scalar(
        select(User).where(
            func.lower(User.email) == normalized_email
        )
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "email_already_exists",
                "message": (
                    "User with this email already exists"
                ),
            },
        )

    user = User(
        email=normalized_email,
        password_hash=hash_password(
            user_data.password
        ),
        role=user_data.role.value,
        status=user_data.status.value,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_current_user_profile(
    current_user: CurrentUser,
) -> User:
    return current_user

@router.get(
    "",
    response_model=UserListResponse,
    dependencies=[
        Depends(require_roles(UserRole.ADMIN)),
    ],
)
def list_users(
    db: DbSession,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    role: UserRole | None = None,
    user_status: UserStatus | None = Query(
        default=None,
        alias="status",
    ),
    email: str | None = Query(
        default=None,
        min_length=1,
    ),
) -> UserListResponse:
    filters = []

    if role is not None:
        filters.append(User.role == role.value)

    if user_status is not None:
        filters.append(
            User.status == user_status.value
        )

    if email is not None:
        normalized_email = email.strip().lower()

        filters.append(
            func.lower(User.email).contains(
                normalized_email
            )
        )

    query = select(User)
    count_query = (
        select(func.count())
        .select_from(User)
    )

    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)

    total = db.scalar(count_query) or 0
    offset = (page - 1) * limit

    users = db.scalars(
        query
        .order_by(User.id)
        .offset(offset)
        .limit(limit)
    ).all()

    pages = (
        (total + limit - 1) // limit
        if total > 0
        else 0
    )

    return UserListResponse(
        items=list(users),
        pagination={
            "page": page,
            "limit": limit,
            "total": total,
            "pages": pages,
        },
    )

@router.get(
    "/{user_id}",
    response_model=UserResponse,
    dependencies=[
        Depends(require_roles(UserRole.ADMIN)),
    ],
)
def get_user_by_id(
    user_id: int,
    db: DbSession,
) -> User:
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "user_not_found",
                "message": "User not found",
            },
        )

    return user

@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    dependencies=[
        Depends(require_roles(UserRole.ADMIN)),
    ],
)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: DbSession,
) -> User:
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "user_not_found",
                "message": "User not found",
            },
        )

    update_data = user_data.model_dump(
        exclude_unset=True,
    )

    if "email" in update_data:
        normalized_email = (
            str(update_data["email"])
            .strip()
            .lower()
        )

        existing_user = db.scalar(
            select(User).where(
                User.id != user_id,
                func.lower(User.email) == normalized_email,
            )
        )

        if existing_user is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": "email_already_exists",
                    "message": (
                        "User with this email already exists"
                    ),
                },
            )

        update_data["email"] = normalized_email

    if "password" in update_data:
        password = update_data.pop("password")

        user.password_hash = hash_password(password)

    enum_fields = {
        "role",
        "status",
    }

    for field, value in update_data.items():
        if field in enum_fields and value is not None:
            value = value.value

        setattr(user, field, value)

    db.commit()
    db.refresh(user)

    return user