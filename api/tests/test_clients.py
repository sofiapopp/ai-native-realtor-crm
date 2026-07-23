from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone


def future_datetime() -> str:
    return (
        datetime.now(timezone.utc)
        + timedelta(days=1)
    ).isoformat()


def create_client(
    client: TestClient,
    headers: dict[str, str],
    *,
    first_name: str = "Ірина",
    last_name: str = "Коваль",
    phone: int = 380501112233,
    email: str | None = "iryna.koval@example.com",
    notes: str | None = None,
    status: str = "active",
):
    payload = {
        "first_name": first_name,
        "last_name": last_name,
        "phone": phone,
        "email": email,
        "notes": notes,
        "status": status,
    }

    return client.post(
        "/clients",
        json=payload,
        headers=headers,
    )


# =========================================================
# POST /clients
# =========================================================


def test_create_client_success(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = create_client(
        client,
        manager_headers,
        notes="Цікавиться купівлею квартири",
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["first_name"] == "Ірина"
    assert data["last_name"] == "Коваль"
    assert data["phone"] == 380501112233
    assert data["email"] == "iryna.koval@example.com"
    assert data["notes"] == "Цікавиться купівлею квартири"
    assert data["status"] == "active"
    assert "created_at" in data
    assert "updated_at" in data


def test_create_client_with_default_values(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.post(
        "/clients",
        json={
            "first_name": "Олена",
            "last_name": "Мельник",
            "phone": 380671234567,
        },
        headers=manager_headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["status"] == "active"
    assert data["email"] is None
    assert data["notes"] is None


def test_create_client_duplicate_phone(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    first_response = create_client(client, manager_headers)

    second_response = create_client(
        client,
        manager_headers,
        first_name="Марія",
        last_name="Бондар",
        email="maria.bondar@example.com",
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["detail"]["error"] == "client_already_exists"


def test_create_client_duplicate_email(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    first_response = create_client(client, manager_headers)

    second_response = create_client(
        client,
        manager_headers,
        first_name="Марія",
        last_name="Бондар",
        phone=380671234567,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["detail"]["error"] == "client_already_exists"


def test_create_client_validation_error(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.post(
        "/clients",
        json={
            "first_name": "",
            "last_name": "Коваль",
            "phone": -10,
            "email": "wrong-email",
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


# =========================================================
# GET /clients
# =========================================================


def test_list_clients(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_client(client, manager_headers)

    create_client(
        client,
        manager_headers,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    response = client.get(
        "/clients",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 2
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["limit"] == 20
    assert data["pagination"]["total"] == 2
    assert data["pagination"]["pages"] == 1


def test_list_clients_returns_empty_list(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/clients",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["pagination"]["total"] == 0
    assert data["pagination"]["pages"] == 0


def test_list_clients_pagination(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_client(client, manager_headers)

    create_client(
        client,
        manager_headers,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    response = client.get(
        "/clients",
        params={
            "page": 1,
            "limit": 1,
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["limit"] == 1
    assert data["pagination"]["total"] == 2
    assert data["pagination"]["pages"] == 2


def test_list_clients_search_by_first_name(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_client(client, manager_headers)

    create_client(
        client,
        manager_headers,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    response = client.get(
        "/clients",
        params={"search": "Олена"},
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["first_name"] == "Олена"
    assert data["pagination"]["total"] == 1


def test_list_clients_search_by_last_name(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_client(client, manager_headers)

    response = client.get(
        "/clients",
        params={"search": "Коваль"},
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["last_name"] == "Коваль"


def test_list_clients_search_by_email(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_client(client, manager_headers)

    response = client.get(
        "/clients",
        params={"search": "iryna.koval"},
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["email"] == "iryna.koval@example.com"


def test_list_clients_search_by_phone(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_client(client, manager_headers)

    response = client.get(
        "/clients",
        params={"search": "380501"},
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["phone"] == 380501112233


def test_list_clients_filter_by_status(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_client(client, manager_headers)

    create_client(
        client,
        manager_headers,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
        status="inactive",
    )

    response = client.get(
        "/clients",
        params={"status": "inactive"},
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "inactive"


def test_list_clients_invalid_page(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/clients",
        params={"page": 0},
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_list_clients_invalid_limit(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/clients",
        params={"limit": 101},
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_list_clients_invalid_status(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/clients",
        params={"status": "blocked"},
        headers=manager_headers,
    )

    assert response.status_code == 422


# =========================================================
# GET /clients/{client_id}
# =========================================================


def test_get_client_by_id(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_response = create_client(client, manager_headers)
    client_id = create_response.json()["id"]

    response = client.get(
        f"/clients/{client_id}",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == client_id
    assert data["first_name"] == "Ірина"
    assert data["last_name"] == "Коваль"
    assert data["phone"] == 380501112233


def test_get_client_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/clients/999999",
        headers=manager_headers,
    )

    assert response.status_code == 404

    data = response.json()

    assert data["detail"]["error"] == "client_not_found"
    assert data["detail"]["message"] == "Client not found"


def test_get_client_invalid_id(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/clients/not-a-number",
        headers=manager_headers,
    )

    assert response.status_code == 422


# =========================================================
# PATCH /clients/{client_id}
# =========================================================


def test_update_client_success(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_response = create_client(client, manager_headers)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={
            "first_name": "Ірина-Марія",
            "notes": "Готова до перегляду",
            "status": "inactive",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == client_id
    assert data["first_name"] == "Ірина-Марія"
    assert data["notes"] == "Готова до перегляду"
    assert data["status"] == "inactive"
    assert data["last_name"] == "Коваль"
    assert data["phone"] == 380501112233
    assert data["email"] == "iryna.koval@example.com"


def test_update_client_phone(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_response = create_client(client, manager_headers)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={"phone": 380991112233},
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["phone"] == 380991112233


def test_update_client_clear_email(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_response = create_client(client, manager_headers)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={"email": None},
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["email"] is None


def test_update_client_empty_body(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_response = create_client(client, manager_headers)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={},
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_update_client_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.patch(
        "/clients/999999",
        json={"status": "inactive"},
        headers=manager_headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"]["error"] == "client_not_found"


def test_update_client_duplicate_phone(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    first_response = create_client(client, manager_headers)
    first_client_id = first_response.json()["id"]

    second_response = create_client(
        client,
        manager_headers,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    second_client_phone = second_response.json()["phone"]

    response = client.patch(
        f"/clients/{first_client_id}",
        json={"phone": second_client_phone},
        headers=manager_headers,
    )

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "client_already_exists"


def test_update_client_duplicate_email(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    first_response = create_client(client, manager_headers)
    first_client_id = first_response.json()["id"]

    second_response = create_client(
        client,
        manager_headers,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    second_client_email = second_response.json()["email"]

    response = client.patch(
        f"/clients/{first_client_id}",
        json={"email": second_client_email},
        headers=manager_headers,
    )

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "client_already_exists"


def test_update_client_validation_error(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    create_response = create_client(client, manager_headers)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={
            "first_name": "",
            "phone": -5,
            "email": "incorrect-email",
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


# =========================================================
# AUTHORIZATION
# =========================================================


def test_list_clients_without_token(client: TestClient) -> None:
    response = client.get("/clients")

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"
    assert response.headers["www-authenticate"] == "Bearer"


def test_list_clients_with_invalid_token(client: TestClient) -> None:
    response = client.get(
        "/clients",
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "invalid_token"
    assert response.headers["www-authenticate"] == "Bearer"


def test_list_clients_forbidden_for_realtor(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.get(
        "/clients",
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"

def test_realtor_can_get_client_through_own_viewing(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    realtor_headers: dict[str, str],
) -> None:
    client_response = client.post(
        "/clients",
        json={
            "first_name": "Ірина",
            "last_name": "Коваль",
            "phone": 380501119901,
            "email": "related.client@example.com",
            "status": "active",
        },
        headers=manager_headers,
    )

    assert client_response.status_code == 201
    created_client = client_response.json()

    property_response = client.post(
        "/properties",
        json={
            "title": "Пов’язана квартира",
            "property_type": "apartment",
            "listing_type": "sale",
            "city": "Львів",
            "street": "Городоцька",
            "building_number": "101",
            "apartment_number": "12",
            "price": 100000,
            "area": 70,
            "rooms": 3,
            "status": "available",
        },
        headers=admin_headers,
    )

    assert property_response.status_code == 201
    created_property = property_response.json()

    inquiry_response = client.post(
        "/inquiries",
        json={
            "client_id": created_client["id"],
            "property_id": created_property["id"],
            "type": "viewing_request",
        },
        headers=manager_headers,
    )

    assert inquiry_response.status_code == 201
    inquiry = inquiry_response.json()

    viewing_response = client.post(
        "/viewings",
        json={
            "inquiry_id": inquiry["id"],
            "realtor_id": realtor_user.id,
            "scheduled_at": future_datetime(),
        },
        headers=manager_headers,
    )

    assert viewing_response.status_code == 201

    response = client.get(
        f"/clients/{created_client['id']}",
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == created_client["id"]


def test_realtor_cannot_get_unrelated_client(
    client: TestClient,
    manager_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_response = client.post(
        "/clients",
        json={
            "first_name": "Оксана",
            "last_name": "Мельник",
            "phone": 380501119902,
            "email": "unrelated.client@example.com",
            "status": "active",
        },
        headers=manager_headers,
    )

    assert create_response.status_code == 201
    created_client = create_response.json()

    response = client.get(
        f"/clients/{created_client['id']}",
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert (
        response.json()["detail"]["error"]
        == "client_access_forbidden"
    )