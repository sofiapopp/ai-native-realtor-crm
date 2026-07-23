from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, hash_password
from app.models.enums import UserRole, UserStatus
from app.models.user import User


def create_test_user(
    db_session: Session,
    *,
    email: str = "manager@example.com",
    password: str = "password123",
    role: str = UserRole.MANAGER.value,
    status: str = UserStatus.ACTIVE.value,
) -> User:
    user = User(
        email=email,
        password_hash=hash_password(password),
        role=role,
        status=status,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def test_login_success(
    client: TestClient,
    db_session: Session,
) -> None:
    user = create_test_user(db_session)

    response = client.post(
        "/auth/login",
        json={
            "email": "manager@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"

    payload = decode_access_token(data["access_token"])

    assert payload["sub"] == str(user.id)
    assert "iat" in payload
    assert "exp" in payload


def test_login_wrong_password(
    client: TestClient,
    db_session: Session,
) -> None:
    create_test_user(db_session)

    response = client.post(
        "/auth/login",
        json={
            "email": "manager@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401

    data = response.json()

    assert data["detail"]["error"] == "invalid_credentials"
    assert data["detail"]["message"] == "Invalid email or password"
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_unknown_email(client: TestClient) -> None:
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 401

    data = response.json()

    assert data["detail"]["error"] == "invalid_credentials"


def test_login_inactive_user(
    client: TestClient,
    db_session: Session,
) -> None:
    create_test_user(
        db_session,
        status=UserStatus.INACTIVE.value,
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "manager@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 403

    data = response.json()

    assert data["detail"]["error"] == "inactive_user"
    assert data["detail"]["message"] == "User account is inactive"


def test_login_invalid_email(client: TestClient) -> None:
    response = client.post(
        "/auth/login",
        json={
            "email": "not-an-email",
            "password": "password123",
        },
    )

    assert response.status_code == 422


def test_login_empty_password(client: TestClient) -> None:
    response = client.post(
        "/auth/login",
        json={
            "email": "manager@example.com",
            "password": "",
        },
    )

    assert response.status_code == 422