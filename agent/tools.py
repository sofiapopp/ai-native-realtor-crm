"""Tools for the real-estate CRM agent."""

from __future__ import annotations

from typing import Any, Literal

from agents import function_tool

from agent.crm_client import crm_client
from agent.tool_runtime import trace_and_guard_tool


@function_tool
@trace_and_guard_tool("search_clients")
def search_clients(
    phone: int,
) -> dict[str, Any]:
    """Search for a CRM client by phone number."""

    return crm_client.get(
        "/clients",
        params={
            "search": str(phone),
        },
    )


@function_tool
@trace_and_guard_tool("create_client")
def create_client(
    first_name: str,
    last_name: str,
    phone: int,
    email: str | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Create a new client after checking for duplicates."""

    payload: dict[str, Any] = {
        "first_name": first_name,
        "last_name": last_name,
        "phone": phone,
    }

    if email is not None:
        payload["email"] = email

    if notes is not None:
        payload["notes"] = notes

    return crm_client.post(
        "/clients",
        payload=payload,
    )


@function_tool
@trace_and_guard_tool("search_available_properties")
def search_available_properties(
    city: str,
    street: str,
    building_number: str,
    property_type: Literal[
        "apartment",
        "house",
        "office",
        "commercial",
    ],
    listing_type: Literal[
        "sale",
        "rent",
    ],
) -> dict[str, Any]:
    """
    Search the CRM for an available property by exact address.

    Use this tool for every property search, including apartments,
    houses, offices, and commercial properties for sale or rent.

    property_type values:
    - apartment
    - house
    - office
    - commercial

    listing_type values:
    - sale
    - rent
    """

    result = crm_client.get(
        "/properties",
        params={
            "city": city,
            "property_type": property_type,
            "listing_type": listing_type,
            "status": "available",
        },
    )

    requested_city = city.strip().casefold()
    requested_street = street.strip().casefold()
    requested_building = building_number.strip().casefold()

    matching_items: list[dict[str, Any]] = []

    for property_item in result.get("items", []):
        item_city = str(
            property_item.get("city", "")
        ).strip().casefold()

        item_street = str(
            property_item.get("street", "")
        ).strip().casefold()

        item_building = str(
            property_item.get("building_number", "")
        ).strip().casefold()

        if (
            item_city == requested_city
            and item_street == requested_street
            and item_building == requested_building
        ):
            matching_items.append(property_item)

    return {
        "items": matching_items,
        "total": len(matching_items),
    }


@function_tool
@trace_and_guard_tool("search_realtors")
def search_realtors(
    name: str,
) -> dict[str, Any]:
    """Search CRM realtors by name."""

    return crm_client.get(
        "/realtors",
        params={
            "search": name,
        },
    )


@function_tool
@trace_and_guard_tool("create_inquiry")
def create_inquiry(
    client_id: int,
    property_id: int,
    inquiry_type: Literal[
        "question",
        "sale",
        "rent",
        "viewing_request",
    ],
    message: str | None = None,
) -> dict[str, Any]:
    """Create an inquiry for a client and property."""

    payload: dict[str, Any] = {
        "client_id": client_id,
        "property_id": property_id,
        "type": inquiry_type,
    }

    if message is not None:
        payload["message"] = message

    return crm_client.post(
        "/inquiries",
        payload=payload,
    )


@function_tool
@trace_and_guard_tool("get_inquiry")
def get_inquiry(
    inquiry_id: int,
) -> dict[str, Any]:
    """Read an inquiry by ID."""

    return crm_client.get(
        f"/inquiries/{inquiry_id}",
    )
from datetime import datetime

@function_tool
@trace_and_guard_tool("create_viewing")
def create_viewing(
    inquiry_id: int,
    realtor_id: int,
    scheduled_at: str,
    notes: str | None = None,
) -> dict[str, Any]:
    parsed_datetime = datetime.fromisoformat(
        scheduled_at.replace("Z", "+00:00")
    )

    if parsed_datetime.tzinfo is None:
        scheduled_at = f"{scheduled_at}+03:00"

    payload = {
        "inquiry_id": inquiry_id,
        "realtor_id": realtor_id,
        "scheduled_at": scheduled_at,
        "notes": notes,
    }

    return crm_client.post(
        "/viewings",
        payload=payload,
    )

@function_tool
@trace_and_guard_tool("get_viewing")
def get_viewing(
    viewing_id: int,
) -> dict[str, Any]:
    """Read a viewing by ID."""

    return crm_client.get(
        f"/viewings/{viewing_id}",
    )