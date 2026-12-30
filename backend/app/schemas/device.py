from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

ChipsetFamily = Literal["MTK", "SPD", "QCOM"]


class ChipsetRead(BaseModel):
    id: int
    name: str
    family: ChipsetFamily
    vendor: str | None
    supports_brom: bool
    supports_preloader: bool
    supports_edl: bool
    supports_fdl: bool
    requires_auth: bool
    protocol_version: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DeviceCreate(BaseModel):
    serial: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    chipset_id: int | None = None
    android_version: str | None = Field(default=None, max_length=20)


class DeviceUpdate(BaseModel):
    model: str | None = Field(default=None, max_length=100)
    chipset_id: int | None = None
    android_version: str | None = Field(default=None, max_length=20)


class DeviceSessionCreate(BaseModel):
    device_id: int | None = None
    chipset_name: str | None = Field(default=None, max_length=50)
    detected_mode: str = Field(..., max_length=30)
    usb_vid: int | None = None
    usb_pid: int | None = None
    port_path: str | None = Field(default=None, max_length=200)


class DeviceSessionRead(BaseModel):
    id: int
    device_id: int | None
    chipset_name: str | None
    detected_mode: str
    usb_vid: int | None
    usb_pid: int | None
    port_path: str | None
    connected_at: datetime
    disconnected_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class DeviceRead(BaseModel):
    id: int
    tenant_id: int | None
    serial: str | None
    model: str | None
    chipset_id: int | None
    android_version: str | None
    first_seen_at: datetime
    last_seen_at: datetime
    chipset: ChipsetRead | None = None

    model_config = ConfigDict(from_attributes=True)
