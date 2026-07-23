from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.routers.clients import router as clients_router
from app.routers.auth import router as auth_router
from app.routers.properties import router as properties_router

app = FastAPI(title="Real Estate CRM API")
app.include_router(clients_router)
app.include_router(auth_router)
app.include_router(properties_router)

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








