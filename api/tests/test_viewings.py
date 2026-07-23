from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

def create_second_realtor(
    client: TestClient,
    admin_headers: dict[str, str],
) -> dict:
    response = client.post(
        "/users",
        json={
            "email": "second.realtor@example.com",
            "password": "Password123!",
            "role": "realtor",
            "status": "active",
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    return response.json()


def future_datetime(
    *,
    hours: int = 24,
) -> str:
    return (
        datetime.now(timezone.utc)
        + timedelta(hours=hours)
    ).isoformat()


def create_client(
    client: TestClient,
    manager_headers: dict[str, str],
    *,
    suffix: int = 1,
) -> dict:
    response = client.post(
        "/clients",
        json={
            "first_name": "Ірина",
            "last_name": "Коваль",
            "phone": 380501112000 + suffix,
            "email": f"iryna.koval{suffix}@example.com",
            "status": "active",
        },
        headers=manager_headers,
    )

    assert response.status_code == 201
    return response.json()


def create_property(
    client: TestClient,
    admin_headers: dict[str, str],
    *,
    suffix: int = 1,
) -> dict:
    response = client.post(
        "/properties",
        json={
            "title": f"Квартира для перегляду {suffix}",
            "property_type": "apartment",
            "listing_type": "sale",
            "city": "Львів",
            "street": "Зелена",
            "building_number": str(10 + suffix),
            "apartment_number": str(5 + suffix),
            "price": 90000,
            "area": 60,
            "rooms": 2,
            "status": "available",
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    return response.json()


def create_inquiry(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    *,
    suffix: int = 1,
) -> dict:
    created_client = create_client(
        client,
        manager_headers,
        suffix=suffix,
    )

    created_property = create_property(
        client,
        admin_headers,
        suffix=suffix,
    )

    response = client.post(
        "/inquiries",
        json={
            "client_id": created_client["id"],
            "property_id": created_property["id"],
            "type": "viewing_request",
            "message": "Клієнт хоче переглянути об’єкт",
        },
        headers=manager_headers,
    )

    assert response.status_code == 201
    return response.json()

def create_viewing(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    *,
    scheduled_at: str | None = None,
) -> dict:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.post(
        "/viewings",
        json={
            "inquiry_id": inquiry["id"],
            "realtor_id": realtor_user.id,
            "scheduled_at": (
                scheduled_at or future_datetime()
            ),
            "notes": "Зателефонувати клієнту",
        },
        headers=manager_headers,
    )

    assert response.status_code == 201
    return response.json()

def test_create_viewing_success(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    scheduled_at = future_datetime()

    response = client.post(
        "/viewings",
        json={
            "inquiry_id": inquiry["id"],
            "realtor_id": realtor_user.id,
            "scheduled_at": scheduled_at,
            "notes": "Клієнт очікує дзвінок",
        },
        headers=manager_headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["inquiry_id"] == inquiry["id"]
    assert data["realtor_id"] == realtor_user.id
    assert data["status"] == "scheduled"
    assert data["notes"] == "Клієнт очікує дзвінок"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_viewing_inquiry_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
    realtor_user,
) -> None:
    response = client.post(
        "/viewings",
        json={
            "inquiry_id": 999999,
            "realtor_id": realtor_user.id,
            "scheduled_at": future_datetime(),
        },
        headers=manager_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "inquiry_not_found"
    )


def test_create_viewing_realtor_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.post(
        "/viewings",
        json={
            "inquiry_id": inquiry["id"],
            "realtor_id": 999999,
            "scheduled_at": future_datetime(),
        },
        headers=manager_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "realtor_not_found"
    )


def test_create_viewing_in_past(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    past_time = (
        datetime.now(timezone.utc)
        - timedelta(hours=1)
    ).isoformat()

    response = client.post(
        "/viewings",
        json={
            "inquiry_id": inquiry["id"],
            "realtor_id": realtor_user.id,
            "scheduled_at": past_time,
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_create_viewing_without_timezone(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
    )

    response = client.post(
        "/viewings",
        json={
            "inquiry_id": inquiry["id"],
            "realtor_id": realtor_user.id,
            "scheduled_at": "2030-01-01T15:00:00",
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_create_viewing_schedule_conflict(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    scheduled_at = future_datetime()

    create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
        scheduled_at=scheduled_at,
    )

    second_inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
        suffix=2,
    )

    response = client.post(
        "/viewings",
        json={
            "inquiry_id": second_inquiry["id"],
            "realtor_id": realtor_user.id,
            "scheduled_at": scheduled_at,
        },
        headers=manager_headers,
    )

    assert response.status_code == 409
    assert (
        response.json()["detail"]["error"]
        == "viewing_schedule_conflict"
    )


def test_realtor_cannot_create_viewing(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.post(
        "/viewings",
        json={
            "inquiry_id": 1,
            "realtor_id": 1,
            "scheduled_at": future_datetime(),
        },
        headers=realtor_headers,
    )

    assert response.status_code == 403


def test_create_viewing_without_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/viewings",
        json={
            "inquiry_id": 1,
            "realtor_id": 1,
            "scheduled_at": future_datetime(),
        },
    )

    assert response.status_code == 401

def test_manager_lists_viewings(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    response = client.get(
        "/viewings",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["pagination"]["total"] == 1
    assert data["items"][0]["id"] == viewing["id"]


def test_realtor_lists_own_viewings(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    realtor_headers: dict[str, str],
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    response = client.get(
        "/viewings",
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total"] == 1
    assert response.json()["items"][0]["id"] == viewing["id"]


def test_manager_gets_viewing_by_id(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    response = client.get(
        f"/viewings/{viewing['id']}",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == viewing["id"]


def test_realtor_gets_own_viewing(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    realtor_headers: dict[str, str],
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    response = client.get(
        f"/viewings/{viewing['id']}",
        headers=realtor_headers,
    )

    assert response.status_code == 200


def test_get_viewing_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/viewings/999999",
        headers=manager_headers,
    )

    assert response.status_code == 404

def test_manager_updates_viewing(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    new_time = future_datetime(hours=48)

    response = client.patch(
        f"/viewings/{viewing['id']}",
        json={
            "scheduled_at": new_time,
            "notes": "Час узгоджено повторно",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert (
        response.json()["notes"]
        == "Час узгоджено повторно"
    )


def test_realtor_completes_own_viewing(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    realtor_headers: dict[str, str],
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    response = client.patch(
        f"/viewings/{viewing['id']}",
        json={
            "status": "completed",
            "notes": "Клієнт зацікавлений",
        },
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_realtor_cannot_change_realtor_id(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    realtor_headers: dict[str, str],
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    response = client.patch(
        f"/viewings/{viewing['id']}",
        json={
            "realtor_id": 999,
        },
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert (
        response.json()["detail"]["error"]
        == "realtor_change_forbidden"
    )


def test_update_viewing_empty_body(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    response = client.patch(
        f"/viewings/{viewing['id']}",
        json={},
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_update_completed_viewing_forbidden(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
) -> None:
    viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
    )

    first_response = client.patch(
        f"/viewings/{viewing['id']}",
        json={
            "status": "completed",
        },
        headers=manager_headers,
    )

    assert first_response.status_code == 200

    second_response = client.patch(
        f"/viewings/{viewing['id']}",
        json={
            "notes": "Спроба повторного редагування",
        },
        headers=manager_headers,
    )

    assert second_response.status_code == 409
    assert (
        second_response.json()["detail"]["error"]
        == "viewing_not_editable"
    )

def test_realtor_lists_only_own_viewings(
    client: TestClient,
    manager_headers: dict[str, str],
    admin_headers: dict[str, str],
    realtor_user,
    realtor_headers: dict[str, str],
) -> None:
    own_viewing = create_viewing(
        client,
        manager_headers,
        admin_headers,
        realtor_user,
        scheduled_at=future_datetime(hours=24),
    )

    second_realtor = create_second_realtor(
        client,
        admin_headers,
    )

    second_inquiry = create_inquiry(
        client,
        manager_headers,
        admin_headers,
        suffix=2,
    )

    second_response = client.post(
        "/viewings",
        json={
            "inquiry_id": second_inquiry["id"],
            "realtor_id": second_realtor["id"],
            "scheduled_at": future_datetime(hours=48),
        },
        headers=manager_headers,
    )

    assert second_response.status_code == 201

    response = client.get(
        "/viewings",
        headers=realtor_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["pagination"]["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == own_viewing["id"]
    assert (
        data["items"][0]["realtor_id"]
        == realtor_user.id
    )