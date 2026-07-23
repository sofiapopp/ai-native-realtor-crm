from fastapi.testclient import TestClient


def valid_property_payload() -> dict:
    return {
        "title": "Двокімнатна квартира в центрі",
        "property_type": "apartment",
        "listing_type": "sale",
        "city": "Львів",
        "street": "Вулиця Шевченка",
        "building_number": "25",
        "apartment_number": "14",
        "price": "95000.00",
        "area": "64.50",
        "rooms": 2,
        "status": "available",
        "description": "Квартира після ремонту",
    }

def create_property(
    client: TestClient,
    admin_headers: dict[str, str],
    **overrides,
):
    payload = valid_property_payload()
    payload.update(overrides)

    return client.post(
        "/properties",
        json=payload,
        headers=admin_headers,
    )

def test_create_property_success(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.post(
        "/properties",
        json=valid_property_payload(),
        headers=admin_headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["title"] == "Двокімнатна квартира в центрі"
    assert data["property_type"] == "apartment"
    assert data["listing_type"] == "sale"
    assert data["city"] == "Львів"
    assert data["street"] == "Вулиця Шевченка"
    assert data["building_number"] == "25"
    assert data["apartment_number"] == "14"
    assert data["price"] == "95000.00"
    assert data["area"] == "64.50"
    assert data["rooms"] == 2
    assert data["status"] == "available"
    assert data["description"] == "Квартира після ремонту"
    assert "created_at" in data
    assert "updated_at" in data


def test_create_property_with_default_status(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_property_payload()
    payload.pop("status")

    response = client.post(
        "/properties",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["status"] == "available"


def test_create_property_without_optional_fields(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_property_payload()
    payload.pop("apartment_number")
    payload.pop("rooms")
    payload.pop("description")

    response = client.post(
        "/properties",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["apartment_number"] is None
    assert data["rooms"] is None
    assert data["description"] is None


def test_create_property_duplicate_address(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    payload = valid_property_payload()

    first_response = client.post(
        "/properties",
        json=payload,
        headers=admin_headers,
    )

    second_response = client.post(
        "/properties",
        json=payload,
        headers=admin_headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    data = second_response.json()

    assert data["detail"]["error"] == "property_already_exists"
    assert (
        data["detail"]["message"]
        == "Property with this address already exists"
    )


def test_create_property_same_building_different_apartment(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    first_payload = valid_property_payload()
    second_payload = valid_property_payload()

    second_payload["title"] = "Інша квартира в тому ж будинку"
    second_payload["apartment_number"] = "15"

    first_response = client.post(
        "/properties",
        json=first_payload,
        headers=admin_headers,
    )

    second_response = client.post(
        "/properties",
        json=second_payload,
        headers=admin_headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201


def test_create_property_validation_error(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.post(
        "/properties",
        json={
            "title": "",
            "property_type": "garage",
            "listing_type": "exchange",
            "city": "",
            "street": "",
            "building_number": "",
            "price": "0",
            "area": "-10",
            "rooms": 0,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_create_property_without_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/properties",
        json=valid_property_payload(),
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_create_property_forbidden_for_manager(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.post(
        "/properties",
        json=valid_property_payload(),
        headers=manager_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"


def test_create_property_forbidden_for_realtor(
    client: TestClient,
    realtor_headers: dict[str, str],
) -> None:
    response = client.post(
        "/properties",
        json=valid_property_payload(),
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"

    # =========================================================
# GET /properties
# =========================================================


def test_list_properties_for_admin(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    response = client.get(
        "/properties",
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["title"] == (
        "Двокімнатна квартира в центрі"
    )
    assert data["items"][0]["description"] == (
        "Квартира після ремонту"
    )
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["limit"] == 20
    assert data["pagination"]["total"] == 1
    assert data["pagination"]["pages"] == 1


def test_list_properties_for_manager(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    response = client.get(
        "/properties",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_list_properties_for_realtor(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    response = client.get(
        "/properties",
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_list_properties_returns_empty_list(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/properties",
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["pagination"]["total"] == 0
    assert data["pagination"]["pages"] == 0


def test_list_properties_pagination(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Трикімнатна квартира",
        apartment_number="15",
    )

    response = client.get(
        "/properties",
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


def test_list_properties_search_by_title(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Офіс у діловому центрі",
        property_type="office",
        street="Вулиця Городоцька",
        building_number="100",
        apartment_number=None,
    )

    response = client.get(
        "/properties",
        params={
            "search": "Офіс",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["title"] == (
        "Офіс у діловому центрі"
    )


def test_list_properties_search_by_address(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    response = client.get(
        "/properties",
        params={
            "search": "Шевченка",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_list_properties_filter_by_property_type(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Приватний будинок",
        property_type="house",
        street="Вулиця Зелена",
        building_number="10",
        apartment_number=None,
    )

    response = client.get(
        "/properties",
        params={
            "property_type": "house",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["property_type"] == "house"


def test_list_properties_filter_by_listing_type(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Квартира в оренду",
        listing_type="rent",
        apartment_number="20",
    )

    response = client.get(
        "/properties",
        params={
            "listing_type": "rent",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["listing_type"] == "rent"


def test_list_properties_filter_by_city(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Квартира в Києві",
        city="Київ",
        street="Хрещатик",
        building_number="1",
        apartment_number="5",
    )

    response = client.get(
        "/properties",
        params={
            "city": "Київ",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["city"] == "Київ"


def test_list_properties_filter_by_status(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Зарезервована квартира",
        apartment_number="15",
        status="reserved",
    )

    response = client.get(
        "/properties",
        params={
            "status": "reserved",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "reserved"


def test_list_properties_filter_by_price_range(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Дорожча квартира",
        apartment_number="15",
        price="150000.00",
    )

    response = client.get(
        "/properties",
        params={
            "min_price": "100000",
            "max_price": "200000",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["price"] == "150000.00"


def test_list_properties_filter_by_area_range(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Велика квартира",
        apartment_number="15",
        area="120.00",
    )

    response = client.get(
        "/properties",
        params={
            "min_area": "100",
            "max_area": "150",
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["area"] == "120.00"


def test_list_properties_filter_by_rooms(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Трикімнатна квартира",
        apartment_number="15",
        rooms=3,
    )

    response = client.get(
        "/properties",
        params={
            "rooms": 3,
        },
        headers=manager_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["rooms"] == 3


def test_realtor_sees_only_available_properties(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_property(client, admin_headers)

    create_property(
        client,
        admin_headers,
        title="Зарезервована квартира",
        apartment_number="15",
        status="reserved",
    )

    create_property(
        client,
        admin_headers,
        title="Продана квартира",
        apartment_number="16",
        status="sold",
    )

    response = client.get(
        "/properties",
        headers=realtor_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "available"


def test_realtor_cannot_filter_inactive_properties(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_property(
        client,
        admin_headers,
        status="inactive",
    )

    response = client.get(
        "/properties",
        params={
            "status": "inactive",
        },
        headers=realtor_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["pagination"]["total"] == 0


def test_list_properties_invalid_price_range(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/properties",
        params={
            "min_price": "100000",
            "max_price": "50000",
        },
        headers=manager_headers,
    )

    assert response.status_code == 422

    data = response.json()

    assert data["detail"]["error"] == "invalid_price_range"
    assert (
        data["detail"]["message"]
        == "min_price cannot be greater than max_price"
    )


def test_list_properties_invalid_area_range(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/properties",
        params={
            "min_area": "100",
            "max_area": "50",
        },
        headers=manager_headers,
    )

    assert response.status_code == 422

    data = response.json()

    assert data["detail"]["error"] == "invalid_area_range"
    assert (
        data["detail"]["message"]
        == "min_area cannot be greater than max_area"
    )


def test_list_properties_invalid_query_values(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/properties",
        params={
            "page": 0,
            "limit": 101,
            "rooms": 0,
            "min_price": 0,
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_list_properties_invalid_enums(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/properties",
        params={
            "property_type": "garage",
            "listing_type": "exchange",
            "status": "unknown",
        },
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_list_properties_without_token(
    client: TestClient,
) -> None:
    response = client.get("/properties")

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_list_properties_with_invalid_token(
    client: TestClient,
) -> None:
    response = client.get(
        "/properties",
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "invalid_token"

# =========================================================
# GET /properties/{property_id}
# =========================================================


def test_get_property_by_id_for_admin(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.get(
        f"/properties/{property_id}",
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == property_id
    assert data["title"] == "Двокімнатна квартира в центрі"
    assert data["property_type"] == "apartment"
    assert data["listing_type"] == "sale"
    assert data["status"] == "available"
    assert data["description"] == "Квартира після ремонту"


def test_admin_can_get_unavailable_property(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
        status="reserved",
    )
    property_id = create_response.json()["id"]

    response = client.get(
        f"/properties/{property_id}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "reserved"


def test_manager_can_get_unavailable_property(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
        status="sold",
    )
    property_id = create_response.json()["id"]

    response = client.get(
        f"/properties/{property_id}",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "sold"


def test_realtor_can_get_available_property(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
        status="available",
    )
    property_id = create_response.json()["id"]

    response = client.get(
        f"/properties/{property_id}",
        headers=realtor_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "available"


def test_realtor_cannot_get_reserved_property(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
        status="reserved",
    )
    property_id = create_response.json()["id"]

    response = client.get(
        f"/properties/{property_id}",
        headers=realtor_headers,
    )

    assert response.status_code == 403

    data = response.json()

    assert data["detail"]["error"] == "property_access_forbidden"
    assert (
        data["detail"]["message"]
        == "You do not have access to this property"
    )


def test_realtor_cannot_get_inactive_property(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
        status="inactive",
    )
    property_id = create_response.json()["id"]

    response = client.get(
        f"/properties/{property_id}",
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert (
        response.json()["detail"]["error"]
        == "property_access_forbidden"
    )


def test_get_property_not_found(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/properties/999999",
        headers=manager_headers,
    )

    assert response.status_code == 404

    data = response.json()

    assert data["detail"]["error"] == "property_not_found"
    assert data["detail"]["message"] == "Property not found"


def test_get_property_invalid_id(
    client: TestClient,
    manager_headers: dict[str, str],
) -> None:
    response = client.get(
        "/properties/not-a-number",
        headers=manager_headers,
    )

    assert response.status_code == 422


def test_get_property_without_token(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.get(
        f"/properties/{property_id}",
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_get_property_with_invalid_token(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.get(
        f"/properties/{property_id}",
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "invalid_token"


    # =========================================================
# PATCH /properties/{property_id}
# =========================================================


def test_update_property_success(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "title": "Оновлена двокімнатна квартира",
            "price": "92000.00",
            "status": "reserved",
            "description": "Ціну оновлено після переговорів",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == property_id
    assert data["title"] == "Оновлена двокімнатна квартира"
    assert data["price"] == "92000.00"
    assert data["status"] == "reserved"
    assert (
        data["description"]
        == "Ціну оновлено після переговорів"
    )

    # Поля, яких не було в PATCH, не змінюються.
    assert data["property_type"] == "apartment"
    assert data["listing_type"] == "sale"
    assert data["city"] == "Львів"
    assert data["street"] == "Вулиця Шевченка"
    assert data["building_number"] == "25"
    assert data["apartment_number"] == "14"
    assert data["area"] == "64.50"
    assert data["rooms"] == 2


def test_update_property_type_and_listing_type(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "property_type": "office",
            "listing_type": "rent",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["property_type"] == "office"
    assert data["listing_type"] == "rent"


def test_update_property_address(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "city": "Київ",
            "street": "Хрещатик",
            "building_number": "1",
            "apartment_number": "20",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["city"] == "Київ"
    assert data["street"] == "Хрещатик"
    assert data["building_number"] == "1"
    assert data["apartment_number"] == "20"


def test_update_property_clear_optional_fields(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "apartment_number": None,
            "rooms": None,
            "description": None,
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["apartment_number"] is None
    assert data["rooms"] is None
    assert data["description"] is None


def test_update_property_empty_body(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_property_not_found(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    response = client.patch(
        "/properties/999999",
        json={
            "status": "inactive",
        },
        headers=admin_headers,
    )

    assert response.status_code == 404

    data = response.json()

    assert data["detail"]["error"] == "property_not_found"
    assert data["detail"]["message"] == "Property not found"


def test_update_property_duplicate_address(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    first_response = create_property(
        client,
        admin_headers,
    )
    first_property_id = first_response.json()["id"]

    create_property(
        client,
        admin_headers,
        title="Інша квартира",
        city="Київ",
        street="Хрещатик",
        building_number="1",
        apartment_number="10",
    )

    response = client.patch(
        f"/properties/{first_property_id}",
        json={
            "city": "Київ",
            "street": "Хрещатик",
            "building_number": "1",
            "apartment_number": "10",
        },
        headers=admin_headers,
    )

    assert response.status_code == 409

    data = response.json()

    assert data["detail"]["error"] == "property_already_exists"
    assert (
        data["detail"]["message"]
        == "Property with this address already exists"
    )


def test_update_property_same_address_is_allowed(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "street": "Вулиця Шевченка",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["street"] == "Вулиця Шевченка"


def test_update_property_validation_error(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "title": "",
            "property_type": "garage",
            "listing_type": "exchange",
            "price": "0",
            "area": "-5",
            "rooms": 0,
            "status": "unknown",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_property_without_token(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "status": "inactive",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "not_authenticated"


def test_update_property_forbidden_for_manager(
    client: TestClient,
    admin_headers: dict[str, str],
    manager_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "status": "inactive",
        },
        headers=manager_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"


def test_update_property_forbidden_for_realtor(
    client: TestClient,
    admin_headers: dict[str, str],
    realtor_headers: dict[str, str],
) -> None:
    create_response = create_property(
        client,
        admin_headers,
    )
    property_id = create_response.json()["id"]

    response = client.patch(
        f"/properties/{property_id}",
        json={
            "status": "inactive",
        },
        headers=realtor_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "forbidden"