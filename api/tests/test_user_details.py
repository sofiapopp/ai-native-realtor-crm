from fastapi.testclient import TestClient


def valid_details_payload() -> dict[str, object]:
    return {
        "first_name": "Олег",
        "last_name": "Бойко",
        "phone": 380501112233,
    }


def create_user(
    client: TestClient,
    admin_headers: dict[str, str],
    *,
    email: str = "details.user@example.com",
    role: str = "realtor",
) -> dict[str, object]:
    response = client.post(
        "/users",
        json={
            "email": email,
            "password": "password123",
            "role": role,
            "status": "active",
        },
        headers=admin_headers,
    )

    assert response.status_code == 201

    return response.json()

def test_create_user_details_success(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["user_id"] == user["id"]
    assert data["first_name"] == "Олег"
    assert data["last_name"] == "Бойко"
    assert data["phone"] == 380501112233
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_user_details_duplicate(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    first_response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    second_response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert (
        second_response.json()["detail"]["error"]
        == "user_details_already_exist"
    )


def test_create_user_details_user_not_found(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.post(
        "/users/999999/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "user_not_found"
    )


def test_create_user_details_validation_error(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    response = client.post(
        f"/users/{user['id']}/details",
        json={
            "first_name": "",
            "last_name": "",
            "phone": 0,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_create_user_details_forbidden_for_manager(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=manager_headers,
    )

    assert response.status_code == 403


def test_create_user_details_without_token(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
    )

    assert response.status_code == 401

def test_admin_gets_user_details(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    create_response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    assert create_response.status_code == 201

    response = client.get(
        f"/users/{user['id']}/details",
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["user_id"] == user["id"]
    assert data["first_name"] == "Олег"
    assert data["last_name"] == "Бойко"


def test_user_gets_own_details(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    email = "own.details@example.com"
    password = "password123"

    user = create_user(
        client,
        admin_headers,
        email=email,
    )

    create_response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    assert create_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert login_response.status_code == 200

    user_headers = {
        "Authorization": (
            f"Bearer {login_response.json()['access_token']}"
        ),
    }

    response = client.get(
        f"/users/{user['id']}/details",
        headers=user_headers,
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == user["id"]


def test_user_cannot_get_other_user_details(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
        email="other.user@example.com",
    )

    create_response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    assert create_response.status_code == 201

    response = client.get(
        f"/users/{user['id']}/details",
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert (
        response.json()["detail"]["error"]
        == "user_details_access_forbidden"
    )


def test_get_user_details_not_found(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    response = client.get(
        f"/users/{user['id']}/details",
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "user_details_not_found"
    )


def test_get_user_details_user_not_found(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/users/999999/details",
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "user_not_found"
    )


def test_get_user_details_without_token(
    client: TestClient,
) -> None:
    response = client.get(
        "/users/1/details",
    )

    assert response.status_code == 401

def test_update_user_details_success(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    create_response = client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    assert create_response.status_code == 201

    response = client.patch(
        f"/users/{user['id']}/details",
        json={
            "first_name": "Олександр",
            "phone": 380991112233,
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["first_name"] == "Олександр"
    assert data["last_name"] == "Бойко"
    assert data["phone"] == 380991112233


def test_update_user_details_partial_update(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    response = client.patch(
        f"/users/{user['id']}/details",
        json={
            "last_name": "Іваненко",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["first_name"] == "Олег"
    assert data["last_name"] == "Іваненко"
    assert data["phone"] == 380501112233


def test_update_user_details_empty_body(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    response = client.patch(
        f"/users/{user['id']}/details",
        json={},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_user_details_validation_error(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    response = client.patch(
        f"/users/{user['id']}/details",
        json={
            "phone": 0,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_user_details_not_found(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    response = client.patch(
        f"/users/{user['id']}/details",
        json={
            "first_name": "Нове ім'я",
        },
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "user_details_not_found"
    )


def test_update_user_details_user_not_found(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.patch(
        "/users/999999/details",
        json={
            "first_name": "Нове ім'я",
        },
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "user_not_found"
    )


def test_update_user_details_forbidden_for_manager(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    response = client.patch(
        f"/users/{user['id']}/details",
        json={
            "first_name": "Нове ім'я",
        },
        headers=manager_headers,
    )

    assert response.status_code == 403


def test_update_user_details_without_token(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    user = create_user(
        client,
        admin_headers,
    )

    client.post(
        f"/users/{user['id']}/details",
        json=valid_details_payload(),
        headers=admin_headers,
    )

    response = client.patch(
        f"/users/{user['id']}/details",
        json={
            "first_name": "Нове ім'я",
        },
    )

    assert response.status_code == 401