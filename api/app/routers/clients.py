from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser, require_roles
from app.db.dependencies import get_db
from app.models.client import Client
from app.models.enums import ClientStatus, UserRole
from app.models.inquiry import Inquiry
from app.models.viewing import Viewing
from app.schemas.client import (
    ClientCreate,
    ClientListResponse,
    ClientResponse,
    ClientUpdate,
)


router = APIRouter(
    prefix="/clients",
    tags=["clients"],
)

DbSession = Annotated[
    Session,
    Depends(get_db),
]


@router.post(
    "",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles(UserRole.MANAGER)),
    ],
)
def create_client(
    client_data: ClientCreate,
    db: DbSession,
) -> Client:
    duplicate_conditions = [
        Client.phone == client_data.phone,
    ]

    if client_data.email is not None:
        duplicate_conditions.append(
            Client.email == str(client_data.email)
        )

    existing_client = db.scalar(
        select(Client).where(
            or_(*duplicate_conditions)
        )
    )

    if existing_client is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "client_already_exists",
                "message": (
                    "Client with this phone number "
                    "or email already exists"
                ),
            },
        )

    client = Client(
        **client_data.model_dump(
            mode="json",
        )
    )

    db.add(client)
    db.commit()
    db.refresh(client)

    return client


@router.get(
    "",
    response_model=ClientListResponse,
    dependencies=[
        Depends(require_roles(UserRole.MANAGER)),
    ],
)
def list_clients(
    db: DbSession,
    page: int = Query(
        default=1,
        ge=1,
    ),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    search: str | None = Query(
        default=None,
        min_length=1,
    ),
    client_status: ClientStatus | None = Query(
        default=None,
        alias="status",
    ),
) -> ClientListResponse:
    query = select(Client)
    count_query = (
        select(func.count())
        .select_from(Client)
    )

    filters = []

    if search:
        search_pattern = f"%{search.strip()}%"

        filters.append(
            or_(
                Client.first_name.ilike(
                    search_pattern
                ),
                Client.last_name.ilike(
                    search_pattern
                ),
                Client.email.ilike(
                    search_pattern
                ),
                cast(
                    Client.phone,
                    String,
                ).ilike(search_pattern),
            )
        )

    if client_status is not None:
        filters.append(
            Client.status == client_status.value
        )

    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)

    total = db.scalar(count_query) or 0

    offset = (page - 1) * limit

    clients = db.scalars(
        query
        .order_by(Client.id)
        .offset(offset)
        .limit(limit)
    ).all()

    pages = (
        (total + limit - 1) // limit
        if total > 0
        else 0
    )

    return ClientListResponse(
        items=list(clients),
        pagination={
            "page": page,
            "limit": limit,
            "total": total,
            "pages": pages,
        },
    )


@router.get(
    "/{client_id}",
    response_model=ClientResponse,
)
def get_client(
    client_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Client:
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
                    "can access client details"
                ),
            },
        )

    client = db.get(
        Client,
        client_id,
    )

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "client_not_found",
                "message": "Client not found",
            },
        )

    if current_user.role == UserRole.REALTOR.value:
        related_viewing_id = db.scalar(
            select(Viewing.id)
            .join(
                Inquiry,
                Viewing.inquiry_id == Inquiry.id,
            )
            .where(
                Inquiry.client_id == client_id,
                Viewing.realtor_id
                == current_user.id,
            )
            .limit(1)
        )

        if related_viewing_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": (
                        "client_access_forbidden"
                    ),
                    "message": (
                        "You do not have access "
                        "to this client"
                    ),
                },
            )

    return client


@router.patch(
    "/{client_id}",
    response_model=ClientResponse,
    dependencies=[
        Depends(require_roles(UserRole.MANAGER)),
    ],
)
def update_client(
    client_id: int,
    client_data: ClientUpdate,
    db: DbSession,
) -> Client:
    client = db.get(
        Client,
        client_id,
    )

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "client_not_found",
                "message": "Client not found",
            },
        )

    update_data = client_data.model_dump(
        exclude_unset=True,
        mode="json",
    )

    new_phone = update_data.get("phone")
    new_email = update_data.get("email")

    duplicate_conditions = []

    if new_phone is not None:
        duplicate_conditions.append(
            Client.phone == new_phone
        )

    if new_email is not None:
        duplicate_conditions.append(
            Client.email == new_email
        )

    if duplicate_conditions:
        existing_client = db.scalar(
            select(Client).where(
                Client.id != client_id,
                or_(*duplicate_conditions),
            )
        )

        if existing_client is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": (
                        "client_already_exists"
                    ),
                    "message": (
                        "Client with this phone number "
                        "or email already exists"
                    ),
                },
            )

    for field, value in update_data.items():
        setattr(
            client,
            field,
            value,
        )

    db.commit()
    db.refresh(client)

    return client