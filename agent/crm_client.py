from __future__ import annotations

from typing import Any

import httpx

from agent.config import (
    CRM_API_EMAIL,
    CRM_API_PASSWORD,
    CRM_API_URL,
)


class CRMClient:
    def __init__(self) -> None:
        self._client = httpx.Client(
            base_url=CRM_API_URL,
            timeout=10.0,
        )
        self._access_token: str | None = None

    def login(self) -> None:
        response = self._client.post(
            "/auth/login",
            json={
                "email": CRM_API_EMAIL,
                "password": CRM_API_PASSWORD,
            },
        )
        response.raise_for_status()

        data = response.json()
        self._access_token = data["access_token"]
        self._client.headers["Authorization"] = f"Bearer {self._access_token}"

    def _ensure_authenticated(self) -> None:
        if self._access_token is None:
            self.login()

    def get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> Any:
        self._ensure_authenticated()
        try:
            response = self._client.get(path, params=params)
            response.raise_for_status()
        except httpx.HTTPStatusError as err:
            if err.response.status_code == 401:
                self.login()
                response = self._client.get(path, params=params)
                response.raise_for_status()
            else:
                raise
        return response.json()

    def post(
        self,
        path: str,
        payload: dict[str, Any],
    ) -> Any:
        self._ensure_authenticated()
        try:
            response = self._client.post(path, json=payload)
            response.raise_for_status()
        except httpx.HTTPStatusError as err:
            if err.response.status_code == 401:
                self.login()
                response = self._client.post(path, json=payload)
                response.raise_for_status()
            else:
                raise
        return response.json()

    def close(self) -> None:
        self._client.close()


crm_client = CRMClient()