from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.routers.clients import router as clients_router
from app.routers.auth import router as auth_router
from app.routers.properties import router as properties_router
from app.routers.users import router as users_router
from app.routers.staff import router as staff_router
from app.routers.user_details import router as user_details_router
from app.routers.inquiries import router as inquiries_router
from app.routers.viewings import router as viewings_router

app = FastAPI(title="Real Estate CRM API")
app.include_router(clients_router)
app.include_router(auth_router)
app.include_router(properties_router)
app.include_router(users_router)
app.include_router(staff_router)
app.include_router(user_details_router)
app.include_router(inquiries_router)
app.include_router(viewings_router)

DbSession = Annotated[Session, Depends(get_db)]


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def database_health_check(db: DbSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))

    return {
        "status": "ok",
        "database": "connected",
    }








