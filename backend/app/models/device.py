from datetime import datetime
from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database import Base

chipset_family_enum = Enum(
    "MTK", "SPD", "QCOM", name="chipset_family", create_type=False
)


class Chipset(Base):
    __tablename__ = "chipsets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    family: Mapped[str] = mapped_column(chipset_family_enum, nullable=False)
    vendor: Mapped[str | None] = mapped_column(String(50))
    supports_brom: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_preloader: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_edl: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_fdl: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    requires_auth: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    protocol_version: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int | None] = mapped_column(Integer)
    serial: Mapped[str | None] = mapped_column(String(100), unique=True)
    model: Mapped[str | None] = mapped_column(String(100))
    chipset_id: Mapped[int | None] = mapped_column(ForeignKey("chipsets.id"))
    android_version: Mapped[str | None] = mapped_column(String(20))
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    chipset: Mapped["Chipset | None"] = relationship()
