from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.db.dependencies import get_db
from app.models.enums import UserRole, UserStatus
from app.models.user import User
from app.models.user_details import UserDetails
from app.schemas.staff import (
    StaffDirectoryListResponse,
    StaffDirectoryResponse,
)

router = APIRouter(tags=["staff"])

DbSession = Annotated[Session, Depends(get_db)]

def build_staff_response(
    user: User,
    details: UserDetails,
) -> StaffDirectoryResponse:
    return StaffDirectoryResponse(
        id=user.id,
        first_name=details.first_name,
        last_name=details.last_name,
        phone=details.phone,
    )
@router.get(
    "/realtors",
    response_model=StaffDirectoryListResponse,
    dependencies=[
        Depends(
            require_roles(
                UserRole.ADMIN,
                UserRole.MANAGER,
            )
        ),
    ],
)
def list_realtors(
    db: DbSession,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(
        default=None,
        min_length=1,
    ),
) -> StaffDirectoryListResponse:
    filters = [
        User.role == UserRole.REALTOR.value,
        User.status == UserStatus.ACTIVE.value,
    ]

    if search is not None:
        search_pattern = f"%{search.strip()}%"

        filters.append(
            or_(
                UserDetails.first_name.ilike(search_pattern),
                UserDetails.last_name.ilike(search_pattern),
                func.concat(
                    UserDetails.first_name,
                    " ",
                    UserDetails.last_name,
                ).ilike(search_pattern),
            )
        )

    query = (
        select(User, UserDetails)
        .join(
            UserDetails,
            UserDetails.user_id == User.id,
        )
        .where(*filters)
    )

    count_query = (
        select(func.count())
        .select_from(User)
        .join(
            UserDetails,
            UserDetails.user_id == User.id,
        )
        .where(*filters)
    )

    total = db.scalar(count_query) or 0
    offset = (page - 1) * limit

    rows = db.execute(
        query
        .order_by(
            UserDetails.last_name,
            UserDetails.first_name,
            User.id,
        )
        .offset(offset)
        .limit(limit)
    ).all()

    items = [
        build_staff_response(user, details)
        for user, details in rows
    ]

    pages = (
        (total + limit - 1) // limit
        if total > 0
        else 0
    )

    return StaffDirectoryListResponse(
        items=items,
        pagination={
            "page": page,
            "limit": limit,
            "total": total,
            "pages": pages,
        },
    )

@router.get(
    "/realtors",
    response_model=StaffDirectoryListResponse,
    dependencies=[
        Depends(
            require_roles(
                UserRole.ADMIN,
                UserRole.MANAGER,
            )
        ),
    ],
)
def list_realtors(
    db: DbSession,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(
        default=None,
        min_length=1,
    ),
) -> StaffDirectoryListResponse:
    filters = [
        User.role == UserRole.REALTOR.value,
        User.status == UserStatus.ACTIVE.value,
    ]

    if search is not None:
        search_pattern = f"%{search.strip()}%"

        filters.append(
            or_(
                UserDetails.first_name.ilike(search_pattern),
                UserDetails.last_name.ilike(search_pattern),
                func.concat(
                    UserDetails.first_name,
                    " ",
                    UserDetails.last_name,
                ).ilike(search_pattern),
            )
        )

    query = (
        select(User, UserDetails)
        .join(
            UserDetails,
            UserDetails.user_id == User.id,
        )
        .where(*filters)
    )

    count_query = (
        select(func.count())
        .select_from(User)
        .join(
            UserDetails,
            UserDetails.user_id == User.id,
        )
        .where(*filters)
    )

    total = db.scalar(count_query) or 0
    offset = (page - 1) * limit

    rows = db.execute(
        query
        .order_by(
            UserDetails.last_name,
            UserDetails.first_name,
            User.id,
        )
        .offset(offset)
        .limit(limit)
    ).all()

    items = [
        build_staff_response(user, details)
        for user, details in rows
    ]

    pages = (
        (total + limit - 1) // limit
        if total > 0
        else 0
    )

    return StaffDirectoryListResponse(
        items=items,
        pagination={
            "page": page,
            "limit": limit,
            "total": total,
            "pages": pages,
        },
    )

@router.get(
    "/realtors/{realtor_id}",
    response_model=StaffDirectoryResponse,
    dependencies=[
        Depends(
            require_roles(
                UserRole.ADMIN,
                UserRole.MANAGER,
            )
        ),
    ],
)
def get_realtor(
    realtor_id: int,
    db: DbSession,
) -> StaffDirectoryResponse:
    row = db.execute(
        select(User, UserDetails)
        .join(
            UserDetails,
            UserDetails.user_id == User.id,
        )
        .where(
            User.id == realtor_id,
            User.role == UserRole.REALTOR.value,
            User.status == UserStatus.ACTIVE.value,
        )
    ).first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "realtor_not_found",
                "message": "Active realtor not found",
            },
        )

    user, details = row

    return build_staff_response(user, details)

@router.get(
    "/managers",
    response_model=StaffDirectoryListResponse,
    dependencies=[
        Depends(
            require_roles(
                UserRole.ADMIN,
                UserRole.MANAGER,
                UserRole.REALTOR,
            )
        ),
    ],
)
def list_managers(
    db: DbSession,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(
        default=None,
        min_length=1,
    ),
) -> StaffDirectoryListResponse:
    filters = [
        User.role == UserRole.MANAGER.value,
        User.status == UserStatus.ACTIVE.value,
    ]

    if search is not None:
        search_pattern = f"%{search.strip()}%"

        filters.append(
            or_(
                UserDetails.first_name.ilike(search_pattern),
                UserDetails.last_name.ilike(search_pattern),
                func.concat(
                    UserDetails.first_name,
                    " ",
                    UserDetails.last_name,
                ).ilike(search_pattern),
            )
        )

    query = (
        select(User, UserDetails)
        .join(
            UserDetails,
            UserDetails.user_id == User.id,
        )
        .where(*filters)
    )

    count_query = (
        select(func.count())
        .select_from(User)
        .join(
            UserDetails,
            UserDetails.user_id == User.id,
        )
        .where(*filters)
    )

    total = db.scalar(count_query) or 0
    offset = (page - 1) * limit

    rows = db.execute(
        query
        .order_by(
            UserDetails.last_name,
            UserDetails.first_name,
            User.id,
        )
        .offset(offset)
        .limit(limit)
    ).all()

    items = [
        build_staff_response(user, details)
        for user, details in rows
    ]

    pages = (
        (total + limit - 1) // limit
        if total > 0
        else 0
    )

    return StaffDirectoryListResponse(
        items=items,
        pagination={
            "page": page,
            "limit": limit,
            "total": total,
            "pages": pages,
        },
    )

@router.get(
    "/managers/{manager_id}",
    response_model=StaffDirectoryResponse,
    dependencies=[
        Depends(
            require_roles(
                UserRole.ADMIN,
                UserRole.MANAGER,
                UserRole.REALTOR,
            )
        ),
    ],
)
def get_manager(
    manager_id: int,
    db: DbSession,
) -> StaffDirectoryResponse:
    row = db.execute(
        select(User, UserDetails)
        .join(
            UserDetails,
            UserDetails.user_id == User.id,
        )
        .where(
            User.id == manager_id,
            User.role == UserRole.MANAGER.value,
            User.status == UserStatus.ACTIVE.value,
        )
    ).first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "manager_not_found",
                "message": "Active manager not found",
            },
        )

    user, details = row

    return build_staff_response(user, details)