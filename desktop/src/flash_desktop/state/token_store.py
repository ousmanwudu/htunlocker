import keyring
from keyring.errors import KeyringError

SERVICE = "flash-desktop"

class TokenStore:
    """
    Store JWT tokens in the OS keychain via `keyring`.
    Falls back to None if keyring is unavailable (CI/headless).
    """
    def __init__(self, username: str | None = None):
        self.username = username

    def _key(self, kind: str) -> str:
        return f"{self.username or 'default'}:{kind}"

    def save(self, access: str, refresh: str):
        try:
            keyring.set_password(SERVICE, self._key("access"), access)
            keyring.set_password(SERVICE, self._key("refresh"), refresh)
        except KeyringError:
            pass

    def load(self) -> tuple[str | None, str | None]:
        try:
            return (
                keyring.get_password(SERVICE, self._key("access")),
                keyring.get_password(SERVICE, self._key("refresh")),
            )
        except KeyringError:
            return None, None

    def clear(self):
        try:
            for kind in ("access", "refresh"):
                try:
                    keyring.delete_password(SERVICE, self._key(kind))
                except KeyringError:
                    pass
        except Exception:
            pass