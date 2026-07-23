from datetime import datetime
from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser, require_roles
from app.db.dependencies import get_db
from app.models.enums import UserRole
from app.models.inquiry import Inquiry
from app.models.user import User
from app.models.viewing import Viewing
from app.schemas import (
    PaginationResponse,
    ViewingCreate,
    ViewingListResponse,
    ViewingResponse,
    ViewingUpdate,
)
from app.schemas.viewing import ViewingStatusValue


router = APIRouter(
    prefix="/viewings",
    tags=["Viewings"],
)

DbSession = Annotated[
    Session,
    Depends(get_db),
]

def get_viewing_by_id(
    db: Session,
    viewing_id: int,
) -> Viewing | None:
    return db.get(Viewing, viewing_id)


def get_active_realtor(
    db: Session,
    realtor_id: int,
) -> User | None:
    return db.scalar(
        select(User).where(
            User.id == realtor_id,
            User.role == UserRole.REALTOR.value,
            User.status == "active",
        )
    )


def has_schedule_conflict(
    db: Session,
    realtor_id: int,
    scheduled_at: datetime,
    *,
    excluded_viewing_id: int | None = None,
) -> bool:
    query = select(Viewing.id).where(
        Viewing.realtor_id == realtor_id,
        Viewing.scheduled_at == scheduled_at,
        Viewing.status == "scheduled",
    )

    if excluded_viewing_id is not None:
        query = query.where(
            Viewing.id != excluded_viewing_id
        )

    existing_viewing = db.scalar(
        query.limit(1)
    )

    return existing_viewing is not None

@router.post(
    "",
    response_model=ViewingResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles(UserRole.MANAGER)),
    ],
)
def create_viewing(
    viewing_data: ViewingCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> Viewing:
    inquiry = db.get(
        Inquiry,
        viewing_data.inquiry_id,
    )

    if inquiry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "inquiry_not_found",
                "message": "Inquiry not found",
            },
        )

    if inquiry.manager_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "inquiry_access_forbidden",
                "message": (
                    "You do not have access "
                    "to this inquiry"
                ),
            },
        )

    if inquiry.status in {
        "closed",
        "cancelled",
    }:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "inquiry_inactive",
                "message": (
                    "Cannot create a viewing "
                    "for a closed or cancelled inquiry"
                ),
            },
        )

    realtor = get_active_realtor(
        db=db,
        realtor_id=viewing_data.realtor_id,
    )

    if realtor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "realtor_not_found",
                "message": "Active realtor not found",
            },
        )

    if has_schedule_conflict(
        db=db,
        realtor_id=viewing_data.realtor_id,
        scheduled_at=viewing_data.scheduled_at,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "viewing_schedule_conflict",
                "message": (
                    "Realtor already has a viewing "
                    "at this time"
                ),
            },
        )

    duplicate = db.scalar(
        select(Viewing.id)
        .where(
            Viewing.inquiry_id
            == viewing_data.inquiry_id,
            Viewing.realtor_id
            == viewing_data.realtor_id,
            Viewing.scheduled_at
            == viewing_data.scheduled_at,
        )
        .limit(1)
    )

    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "viewing_already_exists",
                "message": "Viewing already exists",
            },
        )

    viewing = Viewing(
        inquiry_id=viewing_data.inquiry_id,
        realtor_id=viewing_data.realtor_id,
        scheduled_at=viewing_data.scheduled_at,
        notes=viewing_data.notes,
    )

    db.add(viewing)

    inquiry.status = "viewing_scheduled"

    db.commit()
    db.refresh(viewing)

    return viewing

@router.get(
    "",
    response_model=ViewingListResponse,
)
def list_viewings(
    db: DbSession,
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    viewing_status: Annotated[
        ViewingStatusValue | None,
        Query(alias="status"),
    ] = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    inquiry_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    realtor_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
) -> ViewingListResponse:
    if current_user.role not in {
        UserRole.MANAGER.value,
        UserRole.REALTOR.value,
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "forbidden",
                "message": (
                    "Only manager or realtor "
                    "can access viewings"
                ),
            },
        )

    filters = []

    if current_user.role == UserRole.REALTOR.value:
        filters.append(
            Viewing.realtor_id == current_user.id
        )
    elif realtor_id is not None:
        filters.append(
            Viewing.realtor_id == realtor_id
        )

    if viewing_status is not None:
        filters.append(
            Viewing.status == viewing_status
        )

    if inquiry_id is not None:
        filters.append(
            Viewing.inquiry_id == inquiry_id
        )

    if date_from is not None:
        filters.append(
            Viewing.scheduled_at >= date_from
        )

    if date_to is not None:
        filters.append(
            Viewing.scheduled_at <= date_to
        )

    count_query = (
        select(func.count(Viewing.id))
        .where(*filters)
    )

    total = db.scalar(count_query) or 0

    offset = (page - 1) * limit

    viewings = db.scalars(
        select(Viewing)
        .where(*filters)
        .order_by(Viewing.scheduled_at.asc())
        .offset(offset)
        .limit(limit)
    ).all()

    return ViewingListResponse(
        items=[
            ViewingResponse.model_validate(viewing)
            for viewing in viewings
        ],
        pagination=PaginationResponse(
            page=page,
            limit=limit,
            total=total,
            pages=ceil(total / limit) if total else 0,
        ),
    )

@router.get(
    "/{viewing_id}",
    response_model=ViewingResponse,
)
def read_viewing(
    viewing_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Viewing:
    if current_user.role not in {
        UserRole.MANAGER.value,
        UserRole.REALTOR.value,
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "forbidden",
                "message": (
                    "Only manager or realtor "
                    "can access viewings"
                ),
            },
        )

    viewing = get_viewing_by_id(
        db=db,
        viewing_id=viewing_id,
    )

    if viewing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "viewing_not_found",
                "message": "Viewing not found",
            },
        )

    if (
        current_user.role == UserRole.REALTOR.value
        and viewing.realtor_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "viewing_access_forbidden",
                "message": (
                    "You do not have access "
                    "to this viewing"
                ),
            },
        )

    return viewing

@router.patch(
    "/{viewing_id}",
    response_model=ViewingResponse,
)
def update_viewing(
    viewing_id: int,
    viewing_data: ViewingUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> Viewing:
    if current_user.role not in {
        UserRole.MANAGER.value,
        UserRole.REALTOR.value,
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "forbidden",
                "message": (
                    "Only manager or realtor "
                    "can update viewings"
                ),
            },
        )

    viewing = get_viewing_by_id(
        db=db,
        viewing_id=viewing_id,
    )

    if viewing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "viewing_not_found",
                "message": "Viewing not found",
            },
        )

    if (
        current_user.role == UserRole.REALTOR.value
        and viewing.realtor_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "viewing_access_forbidden",
                "message": (
                    "You do not have access "
                    "to this viewing"
                ),
            },
        )

    update_data = viewing_data.model_dump(
        exclude_unset=True,
    )

    if (
        current_user.role == UserRole.REALTOR.value
        and "realtor_id" in update_data
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "realtor_change_forbidden",
                "message": (
                    "Realtor cannot change "
                    "the assigned realtor"
                ),
            },
        )

    if viewing.status in {
        "completed",
        "cancelled",
    }:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "viewing_not_editable",
                "message": (
                    "Completed or cancelled viewing "
                    "cannot be updated"
                ),
            },
        )

    new_realtor_id = update_data.get(
        "realtor_id",
        viewing.realtor_id,
    )

    new_scheduled_at = update_data.get(
        "scheduled_at",
        viewing.scheduled_at,
    )

    if "realtor_id" in update_data:
        realtor = get_active_realtor(
            db=db,
            realtor_id=new_realtor_id,
        )

        if realtor is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": "realtor_not_found",
                    "message": "Active realtor not found",
                },
            )

    if (
        "scheduled_at" in update_data
        or "realtor_id" in update_data
    ):
        if has_schedule_conflict(
            db=db,
            realtor_id=new_realtor_id,
            scheduled_at=new_scheduled_at,
            excluded_viewing_id=viewing.id,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": "viewing_schedule_conflict",
                    "message": (
                        "Realtor already has a viewing "
                        "at this time"
                    ),
                },
            )

    for field_name, value in update_data.items():
        setattr(
            viewing,
            field_name,
            value,
        )

    db.commit()
    db.refresh(viewing)

    return viewing