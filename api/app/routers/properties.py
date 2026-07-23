from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser, require_roles
from app.db.dependencies import get_db
from app.models.enums import (
    ListingType,
    PropertyStatus,
    PropertyType,
    UserRole,
)
from app.models.property import Property
from app.schemas.property import (
    PropertyCreate,
    PropertyListResponse,
    PropertyResponse,
    PropertyUpdate,
)
from app.models.user import User


router = APIRouter(
    prefix="/properties",
    tags=["properties"],
)

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=PropertyResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles(UserRole.ADMIN)),
    ],
)
def create_property(
    property_data: PropertyCreate,
    db: DbSession,
) -> Property:
    existing_property = db.scalar(
        select(Property).where(
            Property.city == property_data.city,
            Property.street == property_data.street,
            Property.building_number == property_data.building_number,
            Property.apartment_number
            == property_data.apartment_number,
        )
    )

    if existing_property is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "property_already_exists",
                "message": "Property with this address already exists",
            },
        )

    property_values = property_data.model_dump()

    property_values["property_type"] = (
        property_data.property_type.value
    )
    property_values["listing_type"] = (
        property_data.listing_type.value
    )
    property_values["status"] = property_data.status.value

    property_item = Property(**property_values)

    db.add(property_item)
    db.commit()
    db.refresh(property_item)

    return property_item

AuthorizedPropertyReader = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.MANAGER,
            UserRole.REALTOR,
        )
    ),
]


@router.get(
    "",
    response_model=PropertyListResponse,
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
@router.get(
    "",
    response_model=PropertyListResponse,
)
def list_properties(
    db: DbSession,
    current_user: AuthorizedPropertyReader,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, min_length=1),
    property_type: PropertyType | None = None,
    listing_type: ListingType | None = None,
    city: str | None = Query(default=None, min_length=1),
    property_status: PropertyStatus | None = Query(
        default=None,
        alias="status",
    ),
    min_price: Decimal | None = Query(default=None, gt=0),
    max_price: Decimal | None = Query(default=None, gt=0),
    min_area: Decimal | None = Query(default=None, gt=0),
    max_area: Decimal | None = Query(default=None, gt=0),
    rooms: int | None = Query(default=None, gt=0),
) -> PropertyListResponse:
    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "invalid_price_range",
                "message": "min_price cannot be greater than max_price",
            },
        )

    if (
        min_area is not None
        and max_area is not None
        and min_area > max_area
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "invalid_area_range",
                "message": "min_area cannot be greater than max_area",
            },
        )

    filters = []

    if search:
        search_pattern = f"%{search.strip()}%"

        filters.append(
            or_(
                Property.title.ilike(search_pattern),
                Property.city.ilike(search_pattern),
                Property.street.ilike(search_pattern),
                Property.building_number.ilike(search_pattern),
                Property.apartment_number.ilike(search_pattern),
                cast(Property.price, String).ilike(search_pattern),
            )
        )

    if property_type is not None:
        filters.append(
            Property.property_type == property_type.value
        )

    if listing_type is not None:
        filters.append(
            Property.listing_type == listing_type.value
        )

    if city is not None:
        filters.append(
            Property.city.ilike(city.strip())
        )

    if property_status is not None:
        filters.append(
            Property.status == property_status.value
        )

    if min_price is not None:
        filters.append(Property.price >= min_price)

    if max_price is not None:
        filters.append(Property.price <= max_price)

    if min_area is not None:
        filters.append(Property.area >= min_area)

    if max_area is not None:
        filters.append(Property.area <= max_area)

    if rooms is not None:
        filters.append(Property.rooms == rooms)

    if current_user.role == UserRole.REALTOR.value:
        filters.append(
            Property.status == PropertyStatus.AVAILABLE.value
        )

    query = select(Property)
    count_query = select(func.count()).select_from(Property)

    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)

    total = db.scalar(count_query) or 0
    offset = (page - 1) * limit

    properties = db.scalars(
        query
        .order_by(Property.id)
        .offset(offset)
        .limit(limit)
    ).all()

    pages = (
        (total + limit - 1) // limit
        if total > 0
        else 0
    )

    return PropertyListResponse(
        items=list(properties),
        pagination={
            "page": page,
            "limit": limit,
            "total": total,
            "pages": pages,
        },
    )


@router.get(
    "/{property_id}",
    response_model=PropertyResponse,
)
def get_property(
    property_id: int,
    db: DbSession,
    current_user: AuthorizedPropertyReader,
) -> Property:
    property_item = db.get(Property, property_id)

    if property_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "property_not_found",
                "message": "Property not found",
            },
        )

    if (
        current_user.role == UserRole.REALTOR.value
        and property_item.status != PropertyStatus.AVAILABLE.value
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "property_access_forbidden",
                "message": "You do not have access to this property",
            },
        )

    return property_item

@router.patch(
    "/{property_id}",
    response_model=PropertyResponse,
    dependencies=[
        Depends(require_roles(UserRole.ADMIN)),
    ],
)
def update_property(
    property_id: int,
    property_data: PropertyUpdate,
    db: DbSession,
) -> Property:
    property_item = db.get(Property, property_id)

    if property_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "property_not_found",
                "message": "Property not found",
            },
        )

    update_data = property_data.model_dump(
        exclude_unset=True,
    )

    address_fields = {
        "city",
        "street",
        "building_number",
        "apartment_number",
    }

    if address_fields.intersection(update_data):
        new_city = update_data.get(
            "city",
            property_item.city,
        )
        new_street = update_data.get(
            "street",
            property_item.street,
        )
        new_building_number = update_data.get(
            "building_number",
            property_item.building_number,
        )
        new_apartment_number = update_data.get(
            "apartment_number",
            property_item.apartment_number,
        )

        existing_property = db.scalar(
            select(Property).where(
                Property.id != property_id,
                Property.city == new_city,
                Property.street == new_street,
                Property.building_number == new_building_number,
                Property.apartment_number == new_apartment_number,
            )
        )

        if existing_property is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": "property_already_exists",
                    "message": "Property with this address already exists",
                },
            )

    enum_fields = {
        "property_type",
        "listing_type",
        "status",
    }

    for field, value in update_data.items():
        if field in enum_fields and value is not None:
            value = value.value

        setattr(property_item, field, value)

    db.commit()
    db.refresh(property_item)

    return property_item