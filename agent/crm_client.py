from __future__ import annotations

from typing import Any

import httpx

from agent.config import (
    CRM_API_EMAIL,
    CRM_API_PASSWORD,
    CRM_API_URL,
)


TOOL_TIMEOUT_SECONDS = 10.0


class CRMClient:
    def __init__(self) -> None:
        self._client = httpx.Client(
            base_url=CRM_API_URL,
            timeout=TOOL_TIMEOUT_SECONDS,
        )
        self._access_token: str | None = None
        self.last_status_code: int | None = None

    def login(self) -> None:
        try:
            response = self._client.post(
                "/auth/login",
                json={
                    "email": CRM_API_EMAIL,
                    "password": CRM_API_PASSWORD,
                },
            )
            self.last_status_code = response.status_code
            response.raise_for_status()

        except httpx.TimeoutException as error:
            raise RuntimeError(
                f"CRM login timed out after "
                f"{TOOL_TIMEOUT_SECONDS} seconds."
            ) from error

        data = response.json()
        self._access_token = data["access_token"]
        self._client.headers["Authorization"] = (
            f"Bearer {self._access_token}"
        )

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
            response = self._client.get(
                path,
                params=params,
            )
            self.last_status_code = response.status_code
            response.raise_for_status()

        except httpx.TimeoutException as error:
            raise RuntimeError(
                f"CRM GET request timed out after "
                f"{TOOL_TIMEOUT_SECONDS} seconds."
            ) from error

        except httpx.HTTPStatusError as error:
            if error.response.status_code == 401:
                self.login()

                try:
                    response = self._client.get(
                        path,
                        params=params,
                    )
                    response.raise_for_status()

                except httpx.TimeoutException as retry_error:
                    raise RuntimeError(
                        f"CRM GET retry timed out after "
                        f"{TOOL_TIMEOUT_SECONDS} seconds."
                    ) from retry_error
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
            response = self._client.post(
                path,
                json=payload,
            )
            self.last_status_code = response.status_code
            response.raise_for_status()

        except httpx.TimeoutException as error:
            raise RuntimeError(
                f"CRM POST request timed out after "
                f"{TOOL_TIMEOUT_SECONDS} seconds."
            ) from error

        except httpx.HTTPStatusError as error:
            if error.response.status_code == 401:
                self.login()

                try:
                    response = self._client.post(
                        path,
                        json=payload,
                    )
                    self.last_status_code = response.status_code
                    response.raise_for_status()

                except httpx.TimeoutException as retry_error:
                    raise RuntimeError(
                        f"CRM POST retry timed out after "
                        f"{TOOL_TIMEOUT_SECONDS} seconds."
                    ) from retry_error

                except httpx.HTTPStatusError as retry_error:
                    raise RuntimeError(
                        f"CRM returned "
                        f"{retry_error.response.status_code}: "
                        f"{retry_error.response.text}"
                    ) from retry_error

            else:
                raise RuntimeError(
                    f"CRM returned {error.response.status_code}: "
                    f"{error.response.text}"
                ) from error

        return response.json()

    def close(self) -> None:
        self._client.close()


crm_client = CRMClient()