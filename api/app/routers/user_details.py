from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import (
    CurrentUser,
    require_roles,
)
from app.db.dependencies import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.models.user_details import UserDetails
from app.schemas.user_details import (
    UserDetailsCreate,
    UserDetailsResponse,
    UserDetailsUpdate,
)


router = APIRouter(
    prefix="/users",
    tags=["User details"],
)

DbSession = Annotated[
    Session,
    Depends(get_db),
]

def get_details_by_user_id(
    db: Session,
    user_id: int,
) -> UserDetails | None:
    return db.scalar(
        select(UserDetails).where(
            UserDetails.user_id == user_id
        )
    )

@router.post(
    "/{user_id}/details",
    response_model=UserDetailsResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles(UserRole.ADMIN)),
    ],
)
def create_user_details(
    user_id: int,
    details_data: UserDetailsCreate,
    db: DbSession,
) -> UserDetails:
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "user_not_found",
                "message": "User not found",
            },
        )

    existing_details = get_details_by_user_id(
        db=db,
        user_id=user_id,
    )

    if existing_details is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "user_details_already_exist",
                "message": "User details already exist",
            },
        )

    details = UserDetails(
        user_id=user_id,
        **details_data.model_dump(),
    )

    db.add(details)
    db.commit()
    db.refresh(details)

    return details

@router.get(
    "/{user_id}/details",
    response_model=UserDetailsResponse,
)
def read_user_details(
    user_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> UserDetails:
    is_admin = (
        current_user.role == UserRole.ADMIN.value
    )
    is_owner = current_user.id == user_id

    if not is_admin and not is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "user_details_access_forbidden",
                "message": (
                    "You do not have access "
                    "to these user details"
                ),
            },
        )

    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "user_not_found",
                "message": "User not found",
            },
        )

    details = get_details_by_user_id(
        db=db,
        user_id=user_id,
    )

    if details is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "user_details_not_found",
                "message": "User details not found",
            },
        )

    return details

@router.patch(
    "/{user_id}/details",
    response_model=UserDetailsResponse,
    dependencies=[
        Depends(require_roles(UserRole.ADMIN)),
    ],
)
def update_user_details(
    user_id: int,
    details_data: UserDetailsUpdate,
    db: DbSession,
) -> UserDetails:
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "user_not_found",
                "message": "User not found",
            },
        )

    details = get_details_by_user_id(
        db=db,
        user_id=user_id,
    )

    if details is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "user_details_not_found",
                "message": "User details not found",
            },
        )

    update_data = details_data.model_dump(
        exclude_unset=True,
    )

    for field_name, value in update_data.items():
        setattr(details, field_name, value)

    db.commit()
    db.refresh(details)

    return details