import uuid
from datetime import datetime
from sqlalchemy import (
    BigInteger, Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database import Base

storage_type_enum = Enum(
    "EMMC", "UFS", "NAND", "NOR", "UNKNOWN", name="storage_type", create_type=False
)
file_kind_enum = Enum(
    "scatter", "da", "preloader", "fdl1", "fdl2", "pac",
    "programmer", "rawprogram", "patch", "payload", "image",
    name="file_kind", create_type=False,
)
exploit_type_enum = Enum(
    "kamakiri", "amonet", "hashimoto", "carbonara",
    "heapbait", "bypass_utility", "none",
    name="exploit_type", create_type=False,
)


class FileObject(Base):
    __tablename__ = "files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid()
    )
    tenant_id: Mapped[int | None] = mapped_column(Integer)
    bucket: Mapped[str] = mapped_column(String(100), nullable=False)
    object_key: Mapped[str] = mapped_column(Text, nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(file_kind_enum, nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    content_type: Mapped[str | None] = mapped_column(
        String(100), default="application/octet-stream"
    )
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Firmware(Base):
    __tablename__ = "firmwares"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    chipset_id: Mapped[int] = mapped_column(ForeignKey("chipsets.id"), nullable=False)
    android_version: Mapped[str | None] = mapped_column(String(20))
    build_number: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(20))
    storage: Mapped[str] = mapped_column(storage_type_enum, default="UNKNOWN", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    chipset = relationship("Chipset")
    mtk_details: Mapped["MtkFirmwareDetails | None"] = relationship(
        back_populates="firmware", uselist=False, cascade="all, delete-orphan"
    )
    spd_details: Mapped["SpdFirmwareDetails | None"] = relationship(
        back_populates="firmware", uselist=False, cascade="all, delete-orphan"
    )
    qcom_details: Mapped["QcomFirmwareDetails | None"] = relationship(
        back_populates="firmware", uselist=False, cascade="all, delete-orphan"
    )
    partitions: Mapped[list["FirmwarePartition"]] = relationship(
        back_populates="firmware", cascade="all, delete-orphan"
    )


class FirmwarePartition(Base):
    __tablename__ = "firmware_partitions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    firmware_id: Mapped[int] = mapped_column(
        ForeignKey("firmwares.id", ondelete="CASCADE"), nullable=False
    )
    partition_name: Mapped[str] = mapped_column(String(100), nullable=False)
    file_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("files.id"), nullable=False)
    firmware: Mapped["Firmware"] = relationship(back_populates="partitions")


class FirmwareVerification(Base):
    __tablename__ = "firmware_verifications"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    firmware_id: Mapped[int] = mapped_column(
        ForeignKey("firmwares.id", ondelete="CASCADE"), nullable=False
    )
    check_type: Mapped[str] = mapped_column(String(30), nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    detail: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class AvbVerification(Base):
    __tablename__ = "avb_verifications"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    firmware_id: Mapped[int] = mapped_column(
        ForeignKey("firmwares.id", ondelete="CASCADE"), nullable=False
    )
    vbmeta_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("files.id"))
    verified_against: Mapped[str] = mapped_column(String(30), nullable=False)
    key_fingerprint: Mapped[str | None] = mapped_column(String(64))
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    detail: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class MtkFirmwareDetails(Base):
    __tablename__ = "mtk_firmware_details"

    firmware_id: Mapped[int] = mapped_column(
        ForeignKey("firmwares.id", ondelete="CASCADE"), primary_key=True
    )
    scatter_file_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("files.id"), nullable=False)
    da_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("files.id"))
    preloader_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("files.id"))
    protocol: Mapped[str] = mapped_column(String(20), default="xflash_v5", nullable=False)
    is_v6: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    exploit: Mapped[str] = mapped_column(exploit_type_enum, default="none", nullable=False)
    da_is_stock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    firmware: Mapped["Firmware"] = relationship(back_populates="mtk_details")


class SpdFirmwareDetails(Base):
    __tablename__ = "spd_firmware_details"

    firmware_id: Mapped[int] = mapped_column(
        ForeignKey("firmwares.id", ondelete="CASCADE"), primary_key=True
    )
    fdl1_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("files.id"))
    fdl1_addr: Mapped[int | None] = mapped_column(BigInteger)
    fdl2_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("files.id"))
    fdl2_addr: Mapped[int | None] = mapped_column(BigInteger)
    pac_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("files.id"))

    firmware: Mapped["Firmware"] = relationship(back_populates="spd_details")


class QcomFirmwareDetails(Base):
    __tablename__ = "qcom_firmware_details"

    firmware_id: Mapped[int] = mapped_column(
        ForeignKey("firmwares.id", ondelete="CASCADE"), primary_key=True
    )
    programmer_file_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("files.id"), nullable=False)
    rawprogram_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("files.id"))
    patch_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("files.id"))
    storage: Mapped[str] = mapped_column(storage_type_enum, default="UFS", nullable=False)
    pkhash: Mapped[str | None] = mapped_column(String(64))
    edl_variant: Mapped[str | None] = mapped_column(String(30), default="firehose")

    firmware: Mapped["Firmware"] = relationship(back_populates="qcom_details")
