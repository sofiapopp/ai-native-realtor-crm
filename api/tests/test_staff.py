from fastapi.testclient import TestClient

def test_list_realtors_for_manager(
    client: TestClient,
    manager_headers: dict[str, str],
    realtor_details,
) -> None:
    response = client.get(
        "/realtors",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["first_name"] == "Олег"
    assert data["items"][0]["last_name"] == "Бойко"
    assert data["items"][0]["phone"] == 380501112233
    assert data["pagination"]["total"] == 1


def test_list_realtors_search(
    client: TestClient,
    manager_headers: dict[str, str],
    realtor_details,
) -> None:
    response = client.get(
        "/realtors",
        params={
            "search": "Бойко",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_get_realtor_by_id(
    client: TestClient,
    manager_headers: dict[str, str],
    realtor_user,
    realtor_details,
) -> None:
    response = client.get(
        f"/realtors/{realtor_user.id}",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == realtor_user.id
    assert data["first_name"] == "Олег"
    assert data["last_name"] == "Бойко"


def test_get_realtor_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/realtors/999999",
        headers=manager_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "realtor_not_found"
    )


def test_realtor_cannot_list_realtors(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.get(
        "/realtors",
        headers=realtor_headers,
    )

    assert response.status_code == 403


def test_list_realtors_without_token(
    client: TestClient,
) -> None:
    response = client.get("/realtors")

    assert response.status_code == 401


def test_list_managers_for_realtor(
    client: TestClient,
    realtor_headers: dict[str, str],
    manager_details,
) -> None:
    response = client.get(
        "/managers",
        headers=realtor_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["first_name"] == "Марія"
    assert data["items"][0]["last_name"] == "Коваль"
    assert data["items"][0]["phone"] == 380671234567
    assert data["pagination"]["total"] == 1


def test_list_managers_for_manager(
    client: TestClient,
    manager_headers: dict[str, str],
    manager_details,
) -> None:
    response = client.get(
        "/managers",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_list_managers_search(
    client: TestClient,
    realtor_headers: dict[str, str],
    manager_details,
) -> None:
    response = client.get(
        "/managers",
        params={
            "search": "Марія Коваль",
        },
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_get_manager_by_id_for_realtor(
    client: TestClient,
    realtor_headers: dict[str, str],
    manager_user,
    manager_details,
) -> None:
    response = client.get(
        f"/managers/{manager_user.id}",
        headers=realtor_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == manager_user.id
    assert data["first_name"] == "Марія"
    assert data["last_name"] == "Коваль"


def test_get_manager_not_found(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.get(
        "/managers/999999",
        headers=realtor_headers,
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error"]
        == "manager_not_found"
    )


def test_list_managers_without_token(
    client: TestClient,
) -> None:
    response = client.get("/managers")

    assert response.status_code == 401


from sqlalchemy.orm import Session

from app.models.enums import UserStatus


def test_inactive_realtor_is_not_returned(
    client: TestClient,
    manager_headers: dict[str, str],
    realtor_user,
    realtor_details,
    db_session: Session,
) -> None:
    realtor_user.status = UserStatus.INACTIVE.value

    db_session.commit()

    response = client.get(
        "/realtors",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_inactive_manager_is_not_returned(
    client: TestClient,
    realtor_headers: dict[str, str],
    manager_user,
    manager_details,
    db_session: Session,
) -> None:
    manager_user.status = UserStatus.INACTIVE.value

    db_session.commit()

    response = client.get(
        "/managers",
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert response.json()["items"] == []