import httpx
from typing import Optional
from flash_desktop.config import Config
from flash_desktop.state.token_store import TokenStore


class ApiClient:
    """
    Sync httpx client with transparent JWT refresh.
    Designed to be called from QThreadPool workers, not the UI thread.
    """
    def __init__(self, config: Config):
        self.config = config
        self._access: Optional[str] = None
        self._refresh: Optional[str] = None
        self._username: Optional[str] = None
        self._http = httpx.Client(base_url=config.api_base, timeout=30.0)

    # ---- auth ----
    def login(self, username: str, password: str) -> dict:
        r = self._http.post("/auth/login",
                            json={"username": username, "password": password})
        r.raise_for_status()
        data = r.json()
        self._username = username
        self._access = data["access_token"]
        self._refresh = data["refresh_token"]
        TokenStore(username).save(self._access, self._refresh)
        return data

    def set_api_base(self, api_base: str) -> None:
        self.config.api_base = api_base
        self._http.base_url = api_base

    def restore(self) -> bool:
        """Try to restore tokens from keyring; returns True if present."""
        # Load any saved username from config
        username = self.config.get("last_username")
        if not username:
            return False
        access, refresh = TokenStore(username).load()
        if not access:
            return False
        self._username = username
        self._access = access
        self._refresh = refresh
        return True

    def logout(self):
        if self._username:
            TokenStore(self._username).clear()
        self._access = self._refresh = self._username = None

    def _refresh_if_needed(self, resp: httpx.Response) -> bool:
        if resp.status_code != 401 or not self._refresh:
            return False
        try:
            r = self._http.post("/auth/refresh",
                                json={"refresh_token": self._refresh})
            r.raise_for_status()
            data = r.json()
            self._access = data["access_token"]
            self._refresh = data["refresh_token"]
            if self._username:
                TokenStore(self._username).save(self._access, self._refresh)
            return True
        except Exception:
            return False

    def request(self, method: str, path: str, **kwargs) -> httpx.Response:
        headers = kwargs.pop("headers", {})
        if self._access:
            headers.setdefault("Authorization", f"Bearer {self._access}")
        r = self._http.request(method, path, headers=headers, **kwargs)
        if self._refresh_if_needed(r):
            headers["Authorization"] = f"Bearer {self._access}"
            r = self._http.request(method, path, headers=headers, **kwargs)
        return r

    def get(self, path: str, **kw):    return self.request("GET", path, **kw)
    def post(self, path: str, **kw):   return self.request("POST", path, **kw)
    def delete(self, path: str, **kw): return self.request("DELETE", path, **kw)

    def close(self):
        self._http.close()