from fastapi.testclient import TestClient

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.user import User

def valid_user_payload() -> dict:
    return {
        "email": "new.realtor@example.com",
        "password": "TemporaryPassword123",
        "role": "realtor",
        "status": "active",
    }


def test_create_user_success(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["email"] == "new.realtor@example.com"
    assert data["role"] == "realtor"
    assert data["status"] == "active"
    assert "created_at" in data
    assert "updated_at" in data
    assert "password" not in data
    assert "password_hash" not in data


def test_create_user_with_default_status(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload.pop("status")

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["status"] == "active"


def test_create_manager(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "new.manager@example.com"
    payload["role"] = "manager"

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["role"] == "manager"


def test_create_admin(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "second.admin@example.com"
    payload["role"] = "admin"

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["role"] == "admin"


def test_create_inactive_user(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "inactive.realtor@example.com"
    payload["status"] = "inactive"

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["status"] == "inactive"


def test_create_user_normalizes_email(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "New.User@Example.COM"

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["email"] == "new.user@example.com"


def test_create_user_duplicate_email(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()

    first_response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    second_response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    data = second_response.json()

    assert data["detail"]["error"] == "email_already_exists"
    assert (
        data["detail"]["message"]
        == "User with this email already exists"
    )


def test_create_user_duplicate_email_case_insensitive(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    first_payload = valid_user_payload()
    first_payload["email"] = "duplicate@example.com"

    second_payload = valid_user_payload()
    second_payload["email"] = "DUPLICATE@EXAMPLE.COM"

    first_response = client.post(
        "/users",
        json=first_payload,
        headers=admin_headers,
    )

    second_response = client.post(
        "/users",
        json=second_payload,
        headers=admin_headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_create_user_invalid_email(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "not-an-email"

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_create_user_password_too_short(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["password"] = "short"

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_create_user_invalid_role(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["role"] = "owner"

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_create_user_invalid_status(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["status"] = "blocked"

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_create_user_missing_required_fields(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.post(
        "/users",
        json={},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_create_user_without_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/users",
        json=valid_user_payload(),
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_create_user_with_invalid_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/users",
        json=valid_user_payload(),
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "invalid_token"


def test_create_user_forbidden_for_manager(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=manager_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"


def test_create_user_forbidden_for_realtor(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"

def test_create_user_hashes_password(
    client: TestClient,
    admin_headers: dict[str, str],
    db_session: Session,
) -> None:
    payload = valid_user_payload()

    response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201

    user = db_session.scalar(
        select(User).where(
            User.email == payload["email"]
        )
    )

    assert user is not None
    assert user.password_hash != payload["password"]
    assert verify_password(
        payload["password"],
        user.password_hash,
    )


    # =========================================================
# GET /users/me
# =========================================================


def test_get_current_user_for_admin(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users/me",
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["email"] == "admin@example.com"
    assert data["role"] == "admin"
    assert data["status"] == "active"
    assert "created_at" in data
    assert "updated_at" in data
    assert "password_hash" not in data


def test_get_current_user_for_manager(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users/me",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["role"] == "manager"
    assert data["status"] == "active"


def test_get_current_user_for_realtor(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users/me",
        headers=realtor_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["role"] == "realtor"
    assert data["status"] == "active"


def test_get_current_user_without_token(
    client: TestClient,
) -> None:
    response = client.get("/users/me")

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_get_current_user_with_invalid_token(
    client: TestClient,
) -> None:
    response = client.get(
        "/users/me",
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "invalid_token"

    # =========================================================
# GET /users
# =========================================================


def test_list_users_for_admin(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users",
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) >= 1
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["limit"] == 20
    assert data["pagination"]["total"] >= 1
    assert data["pagination"]["pages"] >= 1

    for user in data["items"]:
        assert "password_hash" not in user
        assert "password" not in user


def test_list_users_pagination(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    first_payload = valid_user_payload()
    first_payload["email"] = "first.user@example.com"

    second_payload = valid_user_payload()
    second_payload["email"] = "second.user@example.com"

    client.post(
        "/users",
        json=first_payload,
        headers=admin_headers,
    )

    client.post(
        "/users",
        json=second_payload,
        headers=admin_headers,
    )

    response = client.get(
        "/users",
        params={
            "page": 1,
            "limit": 1,
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["limit"] == 1
    assert data["pagination"]["total"] >= 3
    assert data["pagination"]["pages"] >= 3


def test_list_users_filter_by_role(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    manager_payload = valid_user_payload()
    manager_payload["email"] = "filtered.manager@example.com"
    manager_payload["role"] = "manager"

    realtor_payload = valid_user_payload()
    realtor_payload["email"] = "filtered.realtor@example.com"
    realtor_payload["role"] = "realtor"

    client.post(
        "/users",
        json=manager_payload,
        headers=admin_headers,
    )

    client.post(
        "/users",
        json=realtor_payload,
        headers=admin_headers,
    )

    response = client.get(
        "/users",
        params={
            "role": "manager",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) >= 1

    for user in data["items"]:
        assert user["role"] == "manager"


def test_list_users_filter_by_status(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "inactive.user@example.com"
    payload["status"] = "inactive"

    client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    response = client.get(
        "/users",
        params={
            "status": "inactive",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) >= 1

    for user in data["items"]:
        assert user["status"] == "inactive"


def test_list_users_search_by_email(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "unique.search.user@example.com"

    client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    response = client.get(
        "/users",
        params={
            "email": "unique.search",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert (
        data["items"][0]["email"]
        == "unique.search.user@example.com"
    )


def test_list_users_search_email_case_insensitive(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "case.search@example.com"

    client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    response = client.get(
        "/users",
        params={
            "email": "CASE.SEARCH",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["email"] == "case.search@example.com"


def test_list_users_combined_filters(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "inactive.manager@example.com"
    payload["role"] = "manager"
    payload["status"] = "inactive"

    client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    response = client.get(
        "/users",
        params={
            "role": "manager",
            "status": "inactive",
            "email": "inactive.manager",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["role"] == "manager"
    assert data["items"][0]["status"] == "inactive"
    assert (
        data["items"][0]["email"]
        == "inactive.manager@example.com"
    )


def test_list_users_returns_empty_list(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users",
        params={
            "email": "user-does-not-exist",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["pagination"]["total"] == 0
    assert data["pagination"]["pages"] == 0


def test_list_users_invalid_role(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users",
        params={
            "role": "owner",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_list_users_invalid_status(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users",
        params={
            "status": "blocked",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_list_users_invalid_pagination(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users",
        params={
            "page": 0,
            "limit": 101,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_list_users_without_token(
    client: TestClient,
) -> None:
    response = client.get("/users")

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_list_users_forbidden_for_manager(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users",
        headers=manager_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"


def test_list_users_forbidden_for_realtor(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users",
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"

# =========================================================
# GET /users/{user_id}
# =========================================================


def test_get_user_by_id_for_admin(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )

    user_id = create_response.json()["id"]

    response = client.get(
        f"/users/{user_id}",
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == user_id
    assert data["email"] == "new.realtor@example.com"
    assert data["role"] == "realtor"
    assert data["status"] == "active"
    assert "password_hash" not in data
    assert "password" not in data


def test_get_inactive_user_by_id_for_admin(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()
    payload["email"] = "inactive.by.id@example.com"
    payload["status"] = "inactive"

    create_response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )

    user_id = create_response.json()["id"]

    response = client.get(
        f"/users/{user_id}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "inactive"


def test_get_user_by_id_not_found(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users/999999",
        headers=admin_headers,
    )

    assert response.status_code == 404

    data = response.json()

    assert data["detail"]["error"] == "user_not_found"
    assert data["detail"]["message"] == "User not found"


def test_get_user_by_id_invalid_id(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users/not-a-number",
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_get_user_by_id_without_token(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )

    user_id = create_response.json()["id"]

    response = client.get(
        f"/users/{user_id}",
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_get_user_by_id_forbidden_for_manager(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )

    user_id = create_response.json()["id"]

    response = client.get(
        f"/users/{user_id}",
        headers=manager_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"


def test_get_user_by_id_forbidden_for_realtor(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )

    user_id = create_response.json()["id"]

    response = client.get(
        f"/users/{user_id}",
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"


# =========================================================
# PATCH /users/{user_id}
# =========================================================


def test_update_user_success(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "email": "updated.user@example.com",
            "role": "manager",
            "status": "inactive",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == user_id
    assert data["email"] == "updated.user@example.com"
    assert data["role"] == "manager"
    assert data["status"] == "inactive"
    assert "created_at" in data
    assert "updated_at" in data
    assert "password" not in data
    assert "password_hash" not in data


def test_update_only_user_email(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "email": "changed.email@example.com",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["email"] == "changed.email@example.com"
    assert data["role"] == "realtor"
    assert data["status"] == "active"


def test_update_user_normalizes_email(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "email": "Updated.User@Example.COM",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert (
        response.json()["email"]
        == "updated.user@example.com"
    )


def test_update_user_with_same_email_is_allowed(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "email": "new.realtor@example.com",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert (
        response.json()["email"]
        == "new.realtor@example.com"
    )


def test_update_user_with_same_email_different_case_is_allowed(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "email": "NEW.REALTOR@EXAMPLE.COM",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert (
        response.json()["email"]
        == "new.realtor@example.com"
    )


def test_update_user_duplicate_email(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    first_payload = valid_user_payload()
    first_payload["email"] = "first.update@example.com"

    second_payload = valid_user_payload()
    second_payload["email"] = "second.update@example.com"

    first_response = client.post(
        "/users",
        json=first_payload,
        headers=admin_headers,
    )

    client.post(
        "/users",
        json=second_payload,
        headers=admin_headers,
    )

    first_user_id = first_response.json()["id"]

    response = client.patch(
        f"/users/{first_user_id}",
        json={
            "email": "second.update@example.com",
        },
        headers=admin_headers,
    )

    assert response.status_code == 409

    data = response.json()

    assert data["detail"]["error"] == "email_already_exists"
    assert (
        data["detail"]["message"]
        == "User with this email already exists"
    )


def test_update_user_duplicate_email_case_insensitive(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    first_payload = valid_user_payload()
    first_payload["email"] = "first.case@example.com"

    second_payload = valid_user_payload()
    second_payload["email"] = "existing.case@example.com"

    first_response = client.post(
        "/users",
        json=first_payload,
        headers=admin_headers,
    )

    client.post(
        "/users",
        json=second_payload,
        headers=admin_headers,
    )

    first_user_id = first_response.json()["id"]

    response = client.patch(
        f"/users/{first_user_id}",
        json={
            "email": "EXISTING.CASE@EXAMPLE.COM",
        },
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert (
        response.json()["detail"]["error"]
        == "email_already_exists"
    )


def test_update_user_role(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "role": "manager",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["role"] == "manager"
    assert response.json()["status"] == "active"


def test_update_user_status(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "status": "inactive",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "inactive"


def test_update_user_password(
    client: TestClient,
    admin_headers: dict[str, str],
    db_session: Session,
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    new_password = "NewTemporaryPassword456"

    response = client.patch(
        f"/users/{user_id}",
        json={
            "password": new_password,
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert "password" not in response.json()
    assert "password_hash" not in response.json()

    user = db_session.get(User, user_id)

    assert user is not None
    assert user.password_hash != new_password
    assert verify_password(
        new_password,
        user.password_hash,
    )


def test_old_password_does_not_work_after_update(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()

    create_response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    new_password = "UpdatedPassword456"

    update_response = client.patch(
        f"/users/{user_id}",
        json={
            "password": new_password,
        },
        headers=admin_headers,
    )

    assert update_response.status_code == 200

    old_login_response = client.post(
        "/auth/login",
        json={
            "email": payload["email"],
            "password": payload["password"],
        },
    )

    assert old_login_response.status_code == 401

    new_login_response = client.post(
        "/auth/login",
        json={
            "email": payload["email"],
            "password": new_password,
        },
    )

    assert new_login_response.status_code == 200
    assert "access_token" in new_login_response.json()


def test_inactive_user_cannot_login_after_update(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_user_payload()

    create_response = client.post(
        "/users",
        json=payload,
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    update_response = client.patch(
        f"/users/{user_id}",
        json={
            "status": "inactive",
        },
        headers=admin_headers,
    )

    assert update_response.status_code == 200

    login_response = client.post(
        "/auth/login",
        json={
            "email": payload["email"],
            "password": payload["password"],
        },
    )

    assert login_response.status_code == 403

def test_update_user_empty_body(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_user_not_found(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.patch(
        "/users/999999",
        json={
            "status": "inactive",
        },
        headers=admin_headers,
    )

    assert response.status_code == 404

    data = response.json()

    assert data["detail"]["error"] == "user_not_found"
    assert data["detail"]["message"] == "User not found"


def test_update_user_invalid_id(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.patch(
        "/users/not-a-number",
        json={
            "status": "inactive",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_user_invalid_email(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "email": "not-an-email",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_user_password_too_short(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "password": "short",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_user_invalid_role(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "role": "owner",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_user_invalid_status(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "status": "blocked",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422

def test_update_user_without_token(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "status": "inactive",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_update_user_with_invalid_token(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "status": "inactive",
        },
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "invalid_token"


def test_update_user_forbidden_for_manager(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "status": "inactive",
        },
        headers=manager_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"


def test_update_user_forbidden_for_realtor(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/users",
        json=valid_user_payload(),
        headers=admin_headers,
    )
    user_id = create_response.json()["id"]

    response = client.patch(
        f"/users/{user_id}",
        json={
            "status": "inactive",
        },
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"