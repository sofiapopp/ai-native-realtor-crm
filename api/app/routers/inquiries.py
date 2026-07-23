from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser, require_roles
from app.db.dependencies import get_db
from app.models.client import Client
from app.models.enums import UserRole
from app.models.inquiry import Inquiry
from app.models.property import Property
from app.models.viewing import Viewing
from app.schemas import (
    InquiryCreate,
    InquiryListResponse,
    InquiryResponse,
    InquiryUpdate,
    PaginationResponse,
)
from app.schemas.inquiry import (
    InquiryStatusValue,
    InquiryType,
)


router = APIRouter(
    prefix="/inquiries",
    tags=["Inquiries"],
)

DbSession = Annotated[
    Session,
    Depends(get_db),
]


def get_inquiry_by_id(
    db: Session,
    inquiry_id: int,
) -> Inquiry | None:
    return db.get(Inquiry, inquiry_id)


def realtor_has_inquiry_access(
    db: Session,
    inquiry_id: int,
    realtor_id: int,
) -> bool:
    viewing_exists = db.scalar(
        select(Viewing.id)
        .where(
            Viewing.inquiry_id == inquiry_id,
            Viewing.realtor_id == realtor_id,
        )
        .limit(1)
    )

    return viewing_exists is not None


def get_inquiry_by_id(
    db: Session,
    inquiry_id: int,
) -> Inquiry | None:
    return db.get(Inquiry, inquiry_id)


def realtor_has_inquiry_access(
    db: Session,
    inquiry_id: int,
    realtor_id: int,
) -> bool:
    viewing_exists = db.scalar(
        select(Viewing.id)
        .where(
            Viewing.inquiry_id == inquiry_id,
            Viewing.realtor_id == realtor_id,
        )
        .limit(1)
    )

    return viewing_exists is not None

@router.post(
    "",
    response_model=InquiryResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles(UserRole.MANAGER)),
    ],
)
def create_inquiry(
    inquiry_data: InquiryCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> Inquiry:
    client = db.get(
        Client,
        inquiry_data.client_id,
    )

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "client_not_found",
                "message": "Client not found",
            },
        )

    if client.status != "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "client_inactive",
                "message": (
                    "Cannot create an inquiry "
                    "for an inactive client"
                ),
            },
        )

    property_record = db.get(
        Property,
        inquiry_data.property_id,
    )

    if property_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "property_not_found",
                "message": "Property not found",
            },
        )

    if property_record.status != "available":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "property_unavailable",
                "message": (
                    "Cannot create an inquiry "
                    "for an unavailable property"
                ),
            },
        )

    inquiry = Inquiry(
        client_id=inquiry_data.client_id,
        property_id=inquiry_data.property_id,
        manager_id=current_user.id,
        type=inquiry_data.type,
        message=inquiry_data.message,
    )

    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)

    return inquiry

@router.get(
    "",
    response_model=InquiryListResponse,
)
def list_inquiries(
    db: DbSession,
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[
        str | None,
        Query(min_length=1, max_length=200),
    ] = None,
    inquiry_status: Annotated[
        InquiryStatusValue | None,
        Query(alias="status"),
    ] = None,
    inquiry_type: Annotated[
        InquiryType | None,
        Query(alias="type"),
    ] = None,
    client_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    property_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    manager_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
) -> InquiryListResponse:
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
                    "can access inquiries"
                ),
            },
        )

    filters = []

    if current_user.role == UserRole.REALTOR.value:
        filters.append(
            select(Viewing.id)
            .where(
                Viewing.inquiry_id == Inquiry.id,
                Viewing.realtor_id == current_user.id,
            )
            .exists()
        )

    if inquiry_status is not None:
        filters.append(
            Inquiry.status == inquiry_status
        )

    if inquiry_type is not None:
        filters.append(
            Inquiry.type == inquiry_type
        )

    if client_id is not None:
        filters.append(
            Inquiry.client_id == client_id
        )

    if property_id is not None:
        filters.append(
            Inquiry.property_id == property_id
        )

    if manager_id is not None:
        filters.append(
            Inquiry.manager_id == manager_id
        )

    if search is not None:
        search_pattern = f"%{search.strip()}%"

        filters.append(
            or_(
                Inquiry.message.ilike(search_pattern),
                Client.first_name.ilike(search_pattern),
                Client.last_name.ilike(search_pattern),
                Property.title.ilike(search_pattern),
            )
        )

    base_query = (
        select(Inquiry)
        .join(
            Client,
            Inquiry.client_id == Client.id,
        )
        .join(
            Property,
            Inquiry.property_id == Property.id,
        )
        .where(*filters)
    )

    count_query = (
        select(func.count(Inquiry.id))
        .select_from(Inquiry)
        .join(
            Client,
            Inquiry.client_id == Client.id,
        )
        .join(
            Property,
            Inquiry.property_id == Property.id,
        )
        .where(*filters)
    )

    total = db.scalar(count_query) or 0

    offset = (page - 1) * limit

    inquiries = db.scalars(
        base_query
        .order_by(Inquiry.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return InquiryListResponse(
        items=[
            InquiryResponse.model_validate(inquiry)
            for inquiry in inquiries
        ],
        pagination=PaginationResponse(
            page=page,
            limit=limit,
            total=total,
            pages=ceil(total / limit) if total else 0,
        ),
    )


@router.get(
    "/{inquiry_id}",
    response_model=InquiryResponse,
)
def read_inquiry(
    inquiry_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Inquiry:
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
                    "can access inquiries"
                ),
            },
        )

    inquiry = get_inquiry_by_id(
        db=db,
        inquiry_id=inquiry_id,
    )

    if inquiry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "inquiry_not_found",
                "message": "Inquiry not found",
            },
        )

    if current_user.role == UserRole.REALTOR.value:
        has_access = realtor_has_inquiry_access(
            db=db,
            inquiry_id=inquiry_id,
            realtor_id=current_user.id,
        )

        if not has_access:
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

    return inquiry

@router.patch(
    "/{inquiry_id}",
    response_model=InquiryResponse,
    dependencies=[
        Depends(require_roles(UserRole.MANAGER)),
    ],
)
def update_inquiry(
    inquiry_id: int,
    inquiry_data: InquiryUpdate,
    db: DbSession,
) -> Inquiry:
    inquiry = get_inquiry_by_id(
        db=db,
        inquiry_id=inquiry_id,
    )

    if inquiry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "inquiry_not_found",
                "message": "Inquiry not found",
            },
        )

    update_data = inquiry_data.model_dump(
        exclude_unset=True,
    )

    for field_name, value in update_data.items():
        setattr(
            inquiry,
            field_name,
            value,
        )

    db.commit()
    db.refresh(inquiry)

    return inquiry