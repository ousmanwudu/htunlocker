"""Auth-specific API wrappers for the flash desktop client."""

from typing import Optional

from flash_desktop.api.client import ApiClient


class AuthAPI:
    def __init__(self, client: ApiClient):
        self.client = client

    def login(self, username: str, password: str) -> dict:
        r = self.client.post(
            "/auth/login",
            json={"username": username, "password": password},
        )
        r.raise_for_status()
        return r.json()

    def refresh(self, refresh_token: str) -> dict:
        r = self.client.post("/auth/refresh", json={"refresh_token": refresh_token})
        r.raise_for_status()
        return r.json()

    def me(self) -> dict:
        r = self.client.get("/auth/me")
        r.raise_for_status()
        return r.json()

    def register(
        self,
        username: str,
        email: str,
        password: str,
        tenant_id: Optional[int] = None,
        role: str = "operator",
    ) -> dict:
        payload: dict = {
            "username": username,
            "email": email,
            "password": password,
            "role": role,
        }
        if tenant_id is not None:
            payload["tenant_id"] = tenant_id
        r = self.client.post("/auth/register", json=payload)
        r.raise_for_status()
        return r.json()
