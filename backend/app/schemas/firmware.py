from datetime import datetime
from typing import Any, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator

StorageType = Literal["EMMC", "UFS", "NAND", "NOR", "UNKNOWN"]
FileKind = Literal[
    "scatter", "da", "preloader", "fdl1", "fdl2", "pac",
    "programmer", "rawprogram", "patch", "payload", "image",
]
ExploitType = Literal[
    "kamakiri", "amonet", "hashimoto", "carbonara",
    "heapbait", "bypass_utility", "none",
]


# --- Files & Cross-Tenant Grants ---

class FileObjectCreate(BaseModel):
    bucket: str = Field(..., max_length=100)
    object_key: str
    filename: str = Field(..., max_length=255)
    kind: FileKind
    size_bytes: int = Field(..., ge=0)
    sha256: str = Field(..., min_length=64, max_length=64)
    content_type: str = "application/octet-stream"


class FileObjectRead(BaseModel):
    id: UUID
    tenant_id: int | None
    bucket: str
    object_key: str
    filename: str
    kind: FileKind
    size_bytes: int
    sha256: str
    content_type: str | None
    uploaded_by: int | None
    uploaded_at: datetime
    download_url: str | None = None

    model_config = ConfigDict(from_attributes=True)


class FileGrantCreate(BaseModel):
    file_id: UUID
    grantee_tenant_id: int
    note: str | None = None


class FileGrantRead(BaseModel):
    id: int
    file_id: UUID
    owner_tenant_id: int
    grantee_tenant_id: int
    granted_by: int | None
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Chipset-Specific Firmware Details ---

class MtkDetailsSchema(BaseModel):
    scatter_file_id: UUID
    da_file_id: UUID | None = None
    preloader_file_id: UUID | None = None
    protocol: str = Field(default="xflash_v5", max_length=20)
    is_v6: bool = False
    exploit: ExploitType = "none"
    da_is_stock: bool = False

    model_config = ConfigDict(from_attributes=True)


class SpdDetailsSchema(BaseModel):
    fdl1_file_id: UUID | None = None
    fdl1_addr: int | None = None
    fdl2_file_id: UUID | None = None
    fdl2_addr: int | None = None
    pac_file_id: UUID | None = None

    @model_validator(mode="after")
    def check_pac_or_fdl(self) -> "SpdDetailsSchema":
        has_pac = self.pac_file_id is not None
        has_fdls = self.fdl1_file_id is not None and self.fdl2_file_id is not None
        if not (has_pac or has_fdls):
            raise ValueError("Provide either pac_file_id or both fdl1_file_id and fdl2_file_id")
        return self

    model_config = ConfigDict(from_attributes=True)


class QcomDetailsSchema(BaseModel):
    programmer_file_id: UUID
    rawprogram_file_id: UUID | None = None
    patch_file_id: UUID | None = None
    storage: StorageType = "UFS"
    pkhash: str | None = Field(default=None, min_length=64, max_length=64)
    edl_variant: str = Field(default="firehose", max_length=30)

    model_config = ConfigDict(from_attributes=True)


# --- Base Firmware & AVB Verification ---

class AvbVerificationRead(BaseModel):
    id: int
    firmware_id: int
    vbmeta_file_id: UUID | None
    verified_against: str
    key_fingerprint: str | None
    passed: bool
    detail: dict[str, Any]
    verified_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FirmwareCreate(BaseModel):
    name: str = Field(..., max_length=200)
    chipset_id: int
    android_version: str | None = Field(default=None, max_length=20)
    build_number: str | None = Field(default=None, max_length=100)
    region: str | None = Field(default=None, max_length=20)
    storage: StorageType = "UNKNOWN"
    notes: str | None = None
    mtk_details: MtkDetailsSchema | None = None
    spd_details: SpdDetailsSchema | None = None
    qcom_details: QcomDetailsSchema | None = None


class FirmwareRead(BaseModel):
    id: int
    tenant_id: int | None
    name: str
    chipset_id: int
    android_version: str | None
    build_number: str | None
    region: str | None
    storage: StorageType
    notes: str | None
    created_at: datetime
    updated_at: datetime
    mtk_details: MtkDetailsSchema | None = None
    spd_details: SpdDetailsSchema | None = None
    qcom_details: QcomDetailsSchema | None = None
    avb_verifications: list[AvbVerificationRead] = []

    model_config = ConfigDict(from_attributes=True)
