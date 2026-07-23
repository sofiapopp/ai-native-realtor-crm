from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.models
from app.core.config import settings
from app.db.base import Base
from app.db.dependencies import get_db
from app.main import app

from app.core.security import hash_password
from app.models.enums import UserRole, UserStatus
from app.models.user import User

from app.models.user_details import UserDetails


test_engine = create_engine(
    settings.test_database_url,
    pool_pre_ping=True,
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture(scope="session", autouse=True)
def prepare_test_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    connection = test_engine.connect()
    transaction = connection.begin()

    session = TestingSessionLocal(bind=connection)

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()

@pytest.fixture
def manager_user(db_session: Session) -> User:
    user = User(
        email="manager@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.MANAGER.value,
        status=UserStatus.ACTIVE.value,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def manager_headers(
    client: TestClient,
    manager_user: User,
) -> dict[str, str]:
    response = client.post(
        "/auth/login",
        json={
            "email": manager_user.email,
            "password": "password123",
        },
    )

    assert response.status_code == 200

    access_token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {access_token}",
    }

@pytest.fixture
def realtor_headers(
    client: TestClient,
    db_session: Session,
) -> dict[str, str]:
    user = User(
        email="realtor@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.REALTOR.value,
        status=UserStatus.ACTIVE.value,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    response = client.post(
        "/auth/login",
        json={
            "email": user.email,
            "password": "password123",
        },
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            f"Bearer {response.json()['access_token']}"
        ),
    }

@pytest.fixture
def admin_user(db_session: Session) -> User:
    user = User(
        email="admin@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.ADMIN.value,
        status=UserStatus.ACTIVE.value,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def admin_headers(
    client: TestClient,
    admin_user: User,
) -> dict[str, str]:
    response = client.post(
        "/auth/login",
        json={
            "email": admin_user.email,
            "password": "password123",
        },
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            f"Bearer {response.json()['access_token']}"
        ),
    }


@pytest.fixture
def realtor_user(
    db_session: Session,
) -> User:
    user = User(
        email="realtor@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.REALTOR.value,
        status=UserStatus.ACTIVE.value,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def realtor_headers(
    client: TestClient,
    realtor_user: User,
) -> dict[str, str]:
    response = client.post(
        "/auth/login",
        json={
            "email": realtor_user.email,
            "password": "password123",
        },
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            f"Bearer {response.json()['access_token']}"
        ),
    }


@pytest.fixture
def manager_details(
    db_session: Session,
    manager_user: User,
) -> UserDetails:
    details = UserDetails(
        user_id=manager_user.id,
        first_name="Марія",
        last_name="Коваль",
        phone=380671234567,
    )

    db_session.add(details)
    db_session.commit()
    db_session.refresh(details)

    return details


@pytest.fixture
def realtor_details(
    db_session: Session,
    realtor_user: User,
) -> UserDetails:
    details = UserDetails(
        user_id=realtor_user.id,
        first_name="Олег",
        last_name="Бойко",
        phone=380501112233,
    )

    db_session.add(details)
    db_session.commit()
    db_session.refresh(details)

    return details