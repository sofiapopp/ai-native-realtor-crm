from fastapi.testclient import TestClient


def create_client(
    client: TestClient,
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

    return client.post("/clients", json=payload)


# =========================================================
# POST /clients
# =========================================================


def test_create_client_success(client: TestClient) -> None:
    response = create_client(
        client,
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


def test_create_client_with_default_values(client: TestClient) -> None:
    response = client.post(
        "/clients",
        json={
            "first_name": "Олена",
            "last_name": "Мельник",
            "phone": 380671234567,
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["status"] == "active"
    assert data["email"] is None
    assert data["notes"] is None


def test_create_client_duplicate_phone(client: TestClient) -> None:
    first_response = create_client(client)

    second_response = create_client(
        client,
        first_name="Марія",
        last_name="Бондар",
        email="maria.bondar@example.com",
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    data = second_response.json()

    assert data["detail"]["error"] == "client_already_exists"


def test_create_client_duplicate_email(client: TestClient) -> None:
    first_response = create_client(client)

    second_response = create_client(
        client,
        first_name="Марія",
        last_name="Бондар",
        phone=380671234567,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    data = second_response.json()

    assert data["detail"]["error"] == "client_already_exists"


def test_create_client_validation_error(client: TestClient) -> None:
    response = client.post(
        "/clients",
        json={
            "first_name": "",
            "last_name": "Коваль",
            "phone": -10,
            "email": "wrong-email",
        },
    )

    assert response.status_code == 422


# =========================================================
# GET /clients
# =========================================================


def test_list_clients(client: TestClient) -> None:
    create_client(client)

    create_client(
        client,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    response = client.get("/clients")

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 2
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["limit"] == 20
    assert data["pagination"]["total"] == 2
    assert data["pagination"]["pages"] == 1


def test_list_clients_returns_empty_list(client: TestClient) -> None:
    response = client.get("/clients")

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["pagination"]["total"] == 0
    assert data["pagination"]["pages"] == 0


def test_list_clients_pagination(client: TestClient) -> None:
    create_client(client)

    create_client(
        client,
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
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["limit"] == 1
    assert data["pagination"]["total"] == 2
    assert data["pagination"]["pages"] == 2


def test_list_clients_search_by_first_name(client: TestClient) -> None:
    create_client(client)

    create_client(
        client,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    response = client.get(
        "/clients",
        params={"search": "Олена"},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["first_name"] == "Олена"
    assert data["pagination"]["total"] == 1


def test_list_clients_search_by_last_name(client: TestClient) -> None:
    create_client(client)

    response = client.get(
        "/clients",
        params={"search": "Коваль"},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["last_name"] == "Коваль"


def test_list_clients_search_by_email(client: TestClient) -> None:
    create_client(client)

    response = client.get(
        "/clients",
        params={"search": "iryna.koval"},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["email"] == "iryna.koval@example.com"


def test_list_clients_search_by_phone(client: TestClient) -> None:
    create_client(client)

    response = client.get(
        "/clients",
        params={"search": "380501"},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["phone"] == 380501112233


def test_list_clients_filter_by_status(client: TestClient) -> None:
    create_client(client)

    create_client(
        client,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
        status="inactive",
    )

    response = client.get(
        "/clients",
        params={"status": "inactive"},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "inactive"


def test_list_clients_invalid_page(client: TestClient) -> None:
    response = client.get(
        "/clients",
        params={"page": 0},
    )

    assert response.status_code == 422


def test_list_clients_invalid_limit(client: TestClient) -> None:
    response = client.get(
        "/clients",
        params={"limit": 101},
    )

    assert response.status_code == 422


def test_list_clients_invalid_status(client: TestClient) -> None:
    response = client.get(
        "/clients",
        params={"status": "blocked"},
    )

    assert response.status_code == 422


# =========================================================
# GET /clients/{client_id}
# =========================================================


def test_get_client_by_id(client: TestClient) -> None:
    create_response = create_client(client)
    client_id = create_response.json()["id"]

    response = client.get(f"/clients/{client_id}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == client_id
    assert data["first_name"] == "Ірина"
    assert data["last_name"] == "Коваль"
    assert data["phone"] == 380501112233


def test_get_client_not_found(client: TestClient) -> None:
    response = client.get("/clients/999999")

    assert response.status_code == 404

    data = response.json()

    assert data["detail"]["error"] == "client_not_found"
    assert data["detail"]["message"] == "Client not found"


def test_get_client_invalid_id(client: TestClient) -> None:
    response = client.get("/clients/not-a-number")

    assert response.status_code == 422


# =========================================================
# PATCH /clients/{client_id}
# =========================================================


def test_update_client_success(client: TestClient) -> None:
    create_response = create_client(client)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={
            "first_name": "Ірина-Марія",
            "notes": "Готова до перегляду",
            "status": "inactive",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == client_id
    assert data["first_name"] == "Ірина-Марія"
    assert data["notes"] == "Готова до перегляду"
    assert data["status"] == "inactive"

    # Поля, які не передавалися, не повинні змінитися.
    assert data["last_name"] == "Коваль"
    assert data["phone"] == 380501112233
    assert data["email"] == "iryna.koval@example.com"


def test_update_client_phone(client: TestClient) -> None:
    create_response = create_client(client)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={"phone": 380991112233},
    )

    assert response.status_code == 200
    assert response.json()["phone"] == 380991112233


def test_update_client_clear_email(client: TestClient) -> None:
    create_response = create_client(client)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={"email": None},
    )

    assert response.status_code == 200
    assert response.json()["email"] is None


def test_update_client_empty_body(client: TestClient) -> None:
    create_response = create_client(client)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={},
    )

    assert response.status_code == 422


def test_update_client_not_found(client: TestClient) -> None:
    response = client.patch(
        "/clients/999999",
        json={"status": "inactive"},
    )

    assert response.status_code == 404

    data = response.json()

    assert data["detail"]["error"] == "client_not_found"


def test_update_client_duplicate_phone(client: TestClient) -> None:
    first_response = create_client(client)
    first_client_id = first_response.json()["id"]

    second_response = create_client(
        client,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    second_client_phone = second_response.json()["phone"]

    response = client.patch(
        f"/clients/{first_client_id}",
        json={"phone": second_client_phone},
    )

    assert response.status_code == 409

    data = response.json()

    assert data["detail"]["error"] == "client_already_exists"


def test_update_client_duplicate_email(client: TestClient) -> None:
    first_response = create_client(client)
    first_client_id = first_response.json()["id"]

    second_response = create_client(
        client,
        first_name="Олена",
        last_name="Мельник",
        phone=380671234567,
        email="olena.melnyk@example.com",
    )

    second_client_email = second_response.json()["email"]

    response = client.patch(
        f"/clients/{first_client_id}",
        json={"email": second_client_email},
    )

    assert response.status_code == 409

    data = response.json()

    assert data["detail"]["error"] == "client_already_exists"


def test_update_client_validation_error(client: TestClient) -> None:
    create_response = create_client(client)
    client_id = create_response.json()["id"]

    response = client.patch(
        f"/clients/{client_id}",
        json={
            "first_name": "",
            "phone": -5,
            "email": "incorrect-email",
        },
    )

    assert response.status_code == 422