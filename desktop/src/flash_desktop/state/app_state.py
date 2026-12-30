"""Application state shared across the desktop client."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AppState:
    api_base: str = field(default_factory=lambda: os.getenv("FLASH_API_BASE", ""))
    username: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    last_firmware_id: Optional[int] = None
    last_operation_id: Optional[int] = None
    connected: bool = False

    def to_dict(self) -> dict:
        return {
            "api_base": self.api_base,
            "username": self.username,
            "last_firmware_id": self.last_firmware_id,
            "last_operation_id": self.last_operation_id,
            "connected": self.connected,
        }
