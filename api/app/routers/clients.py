from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models.client import Client
from app.schemas.client import ClientCreate, ClientResponse


router = APIRouter(
    prefix="/clients",
    tags=["clients"],
)

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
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
        select(Client).where(or_(*duplicate_conditions))
    )

    if existing_client is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "client_already_exists",
                "message": "Client with this phone number or email already exists",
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