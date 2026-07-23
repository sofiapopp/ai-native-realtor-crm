from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone

def future_datetime() -> str:
    return (
        datetime.now(timezone.utc)
        + timedelta(days=1)
    ).isoformat()

def client_payload(
    *,
    status: str = "active",
) -> dict[str, object]:
    return {
        "first_name": "Ірина",
        "last_name": "Коваль",
        "phone": 380501112233,
        "email": "iryna.koval@example.com",
        "status": status,
    }


def property_payload(
    *,
    status: str = "available",
) -> dict[str, object]:
    return {
        "title": "Двокімнатна квартира в центрі",
        "property_type": "apartment",
        "listing_type": "sale",
        "city": "Львів",
        "street": "Вулиця Шевченка",
        "building_number": "25",
        "apartment_number": "14",
        "price": 95000,
        "area": 64.5,
        "rooms": 2,
        "status": status,
        "description": "Квартира після ремонту",
    }


def create_client(
    client: TestClient,
    manager_headers: dict[str, str],
    *,
    status: str = "active",
) -> dict[str, object]:
    response = client.post(
        "/clients",
        json=client_payload(status=status),
        headers=manager_headers,
    )

    assert response.status_code == 201

    return response.json()


def create_property(
    client: TestClient,
    admin_headers: dict[str, str],
    *,
    status: str = "available",
) -> dict[str, object]:
    response = client.post(
        "/properties",
        json=property_payload(status=status),
        headers=admin_headers,
    )

    assert response.status_code == 201

    return response.json()


def create_inquiry(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    *,
    inquiry_type: str = "viewing_request",
    message: str | None = "Клієнт хоче переглянути квартиру",
) -> dict[str, object]:
    created_client = create_client(
        client,
        manager_headers,
    )
    created_property = create_property(
        client,
        admin_headers,
    )

    response = client.post(
        "/inquiries",
        json={
            "client_id": created_client["id"],
            "property_id": created_property["id"],
            "type": inquiry_type,
            "message": message,
        },
        headers=manager_headers,
    )


    assert response.status_code == 201

    return response.json()


def test_create_inquiry_success(
    client: TestClient,
    manager_headers: dict[str, str],
    manager_user,
    admin_headers: dict[str, str],
) -> None:
    created_client = create_client(
        client,
        manager_headers,
    )
    created_property = create_property(
        client,
        admin_headers,
    )

    response = client.post(
        "/inquiries",
        json={
            "client_id": created_client["id"],
            "property_id": created_property["id"],
            "type": "viewing_request",
            "message": "Клієнт хоче переглянути квартиру",
        },
        headers=manager_headers,
    )



    assert response.status_code == 201

    data = response.json()

    assert data["client_id"] == created_client["id"]
    assert data["property_id"] == created_property["id"]
    assert data["manager_id"] == manager_user.id
    assert data["type"] == "viewing_request"
    assert data["status"] == "new"
    assert data["message"] == (
        "Клієнт хоче переглянути квартиру"
    )
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_inquiry_without_message(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    created_client = create_client(
        client,
        manager_headers,
    )
    created_property = create_property(
        client,
        admin_headers,
    )

    response = client.post(
        "/inquiries",
        json={
            "client_id": created_client["id"],
            "property_id": created_property["id"],
            "type": "question",
        },
        headers=manager_headers,
    )

    assert response.status_code == 201
    assert response.json()["message"] is None
    assert response.json()["status"] == "new"


def test_create_inquiry_client_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    created_property = create_property(
        client,
        admin_headers,
    )

    response = client.post(
        "/inquiries",
        json={
            "client_id": 999999,
            "property_id": created_property["id"],
            "type": "question",
        },
        headers=manager_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "client_not_found"
    )


def test_create_inquiry_for_inactive_client(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    created_client = create_client(
        client,
        manager_headers,
        status="inactive",
    )
    created_property = create_property(
        client,
        admin_headers,
    )

    response = client.post(
        "/inquiries",
        json={
            "client_id": created_client["id"],
            "property_id": created_property["id"],
            "type": "question",
        },
        headers=manager_headers,
    )

    assert response.status_code == 409
    assert (
        response.json()["detail"]["error"]
        == "client_inactive"
    )


def test_create_inquiry_property_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    created_client = create_client(
        client,
        manager_headers,
    )

    response = client.post(
        "/inquiries",
        json={
            "client_id": created_client["id"],
            "property_id": 999999,
            "type": "question",
        },
        headers=manager_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "property_not_found"
    )


def test_create_inquiry_for_unavailable_property(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    created_client = create_client(
        client,
        manager_headers,
    )
    created_property = create_property(
        client,
        admin_headers,
        status="reserved",
    )

    response = client.post(
        "/inquiries",
        json={
            "client_id": created_client["id"],
            "property_id": created_property["id"],
            "type": "viewing_request",
        },
        headers=manager_headers,
    )

    assert response.status_code == 409
    assert (
        response.json()["detail"]["error"]
        == "property_unavailable"
    )


def test_create_inquiry_validation_error(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.post(
        "/inquiries",
        json={
            "client_id": 0,
            "property_id": -1,
            "type": "invalid_type",
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_create_inquiry_forbidden_for_realtor(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.post(
        "/inquiries",
        json={
            "client_id": 1,
            "property_id": 1,
            "type": "question",
        },
        headers=realtor_headers,
    )

    assert response.status_code == 403


def test_create_inquiry_without_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/inquiries",
        json={
            "client_id": 1,
            "property_id": 1,
            "type": "question",
        },
    )

    assert response.status_code == 401
def test_manager_lists_inquiries(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.get(
        "/inquiries",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["pagination"]["total"] == 1
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["limit"] == 20
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == inquiry["id"]


def test_manager_filters_inquiries_by_status(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    update_response = client.patch(
        f"/inquiries/{inquiry['id']}",
        json={
            "status": "in_progress",
        },
        headers=manager_headers,
    )

    assert update_response.status_code == 200

    response = client.get(
        "/inquiries?status=in_progress",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total"] == 1
    assert (
        response.json()["items"][0]["status"]
        == "in_progress"
    )


def test_manager_filters_inquiries_by_type(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    create_inquiry(
        client,
        manager_headers,
        admin_headers,
        inquiry_type="rent",
    )

    response = client.get(
        "/inquiries?type=rent",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total"] == 1
    assert response.json()["items"][0]["type"] == "rent"


def test_manager_searches_inquiries_by_message(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    create_inquiry(
        client,
        manager_headers,
        admin_headers,
        message="Потрібно уточнити умови продажу",
    )

    response = client.get(
        "/inquiries?search=умови",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total"] == 1


def test_realtor_lists_only_related_inquiries(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.get(
        "/inquiries",
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["pagination"]["total"] == 0


def test_admin_cannot_list_inquiries(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/inquiries",
        headers=admin_headers,
    )

    assert response.status_code == 403


def test_list_inquiries_without_token(
    client: TestClient,
) -> None:
    response = client.get("/inquiries")

    assert response.status_code == 401


def test_list_inquiries_invalid_query(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/inquiries?page=0&limit=0",
        headers=manager_headers,
    )

    assert response.status_code == 422
def test_manager_gets_inquiry_by_id(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.get(
        f"/inquiries/{inquiry['id']}",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == inquiry["id"]


def test_get_inquiry_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/inquiries/999999",
        headers=manager_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "inquiry_not_found"
    )


def test_realtor_cannot_get_unrelated_inquiry(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.get(
        f"/inquiries/{inquiry['id']}",
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert (
        response.json()["detail"]["error"]
        == "inquiry_access_forbidden"
    )


def test_admin_cannot_get_inquiry(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.get(
        "/inquiries/1",
        headers=admin_headers,
    )

    assert response.status_code == 403


def test_manager_updates_inquiry(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.patch(
        f"/inquiries/{inquiry['id']}",
        json={
            "type": "sale",
            "status": "in_progress",
            "message": "Менеджер зв’язався з клієнтом",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["type"] == "sale"
    assert data["status"] == "in_progress"
    assert data["message"] == (
        "Менеджер зв’язався з клієнтом"
    )

    assert data["client_id"] == inquiry["client_id"]
    assert data["property_id"] == inquiry["property_id"]
    assert data["manager_id"] == inquiry["manager_id"]


def test_manager_partially_updates_inquiry(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.patch(
        f"/inquiries/{inquiry['id']}",
        json={
            "status": "closed",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "closed"
    assert response.json()["type"] == inquiry["type"]


def test_manager_clears_inquiry_message(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.patch(
        f"/inquiries/{inquiry['id']}",
        json={
            "message": None,
        },
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["message"] is None


def test_update_inquiry_empty_body(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.patch(
        f"/inquiries/{inquiry['id']}",
        json={},
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_update_inquiry_invalid_status(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.patch(
        f"/inquiries/{inquiry['id']}",
        json={
            "status": "invalid_status",
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_update_inquiry_forbids_relationship_fields(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.patch(
        f"/inquiries/{inquiry['id']}",
        json={
            "client_id": 999,
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_update_inquiry_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.patch(
        "/inquiries/999999",
        json={
            "status": "closed",
        },
        headers=manager_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "inquiry_not_found"
    )


def test_realtor_cannot_update_inquiry(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.patch(
        "/inquiries/1",
        json={
            "status": "closed",
        },
        headers=realtor_headers,
    )

    assert response.status_code == 403


def test_update_inquiry_without_token(
    client: TestClient,
) -> None:
    response = client.patch(
        "/inquiries/1",
        json={
            "status": "closed",
        },
    )

    assert response.status_code == 401


def test_realtor_can_get_related_inquiry(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    realtor_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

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
        f"/inquiries/{inquiry['id']}",
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == inquiry["id"]


def test_realtor_lists_related_inquiry(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    realtor_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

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
        "/inquiries",
        headers=realtor_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["pagination"]["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == inquiry["id"]