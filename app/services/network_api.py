from __future__ import annotations

import httpx

from app.core.config import settings


class NetworkAPIError(RuntimeError):
    pass


class NetworkAPI:
    def __init__(self, base_url: str, username: str, password: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password

    def create_client(self, telegram_id: str) -> str:
        if settings.network_mock:
            return f"mock-config://{telegram_id}"

        try:
            with httpx.Client(timeout=10) as client:
                # TODO: implement real 3x-ui auth + create client
                resp = client.post(
                    f"{self.base_url}/api/clients",
                    json={"telegram_id": telegram_id},
                    auth=(self.username, self.password),
                )
                resp.raise_for_status()
                data = resp.json()
                return data["config"]
        except Exception as exc:  # pragma: no cover - network errors
            raise NetworkAPIError(str(exc)) from exc

    def delete_client(self, telegram_id: str) -> None:
        if settings.network_mock:
            return

        try:
            with httpx.Client(timeout=10) as client:
                resp = client.delete(
                    f"{self.base_url}/api/clients/{telegram_id}",
                    auth=(self.username, self.password),
                )
                resp.raise_for_status()
        except Exception as exc:  # pragma: no cover
            raise NetworkAPIError(str(exc)) from exc
