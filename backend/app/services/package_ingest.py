import os
import re
import tempfile
import zipfile
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from backend.app.models import (
    Chipset,
    Firmware,
    FirmwarePartition,
    MtkFirmwareDetails,
    SpdFirmwareDetails,
)
from backend.app.services.ingest import ingest_file


class _UploadWrapper:
    def __init__(self, path: str, filename: str):
        self.file = open(path, "rb")
        self.filename = filename


async def ingest_mtk_zip(
    db: Session, upload: UploadFile, chipset_id: int, firmware_name: str,
    tenant_id: int,
) -> Firmware:
    chip = db.query(Chipset).filter(Chipset.id == chipset_id).first()
    if chip is None:
        raise ValueError(f"unknown chipset {chipset_id}")

    with tempfile.TemporaryDirectory(prefix="mtk_zip_") as tmp:
        zip_path = os.path.join(tmp, "package.zip")
        with open(zip_path, "wb") as output:
            output.write(await upload.read())

        scatter_file_id = None
        da_file_id = None
        preloader_file_id = None
        partition_files: dict[str, object] = {}
        with zipfile.ZipFile(zip_path) as archive:
            for index, member in enumerate(archive.infolist()):
                if member.is_dir():
                    continue
                filename = os.path.basename(member.filename)
                if not filename:
                    continue
                # Give each archive member its own staging path. Firmware ZIPs
                # commonly repeat basenames in different subdirectories.
                target = os.path.join(tmp, f"{index}_{filename}")
                with archive.open(member) as source, open(target, "wb") as output:
                    while chunk := source.read(1024 * 1024):
                        output.write(chunk)
                kind = _classify_mtk_file(filename)
                wrapped = _UploadWrapper(target, filename)
                try:
                    row = ingest_file(
                        db, wrapped, kind, bucket="firmware", tenant_id=tenant_id
                    )
                finally:
                    wrapped.file.close()
                if kind == "scatter" and scatter_file_id is None:
                    scatter_file_id = row.id
                elif kind == "da" and da_file_id is None:
                    da_file_id = row.id
                elif kind == "preloader" and preloader_file_id is None:
                    preloader_file_id = row.id
                elif kind == "image" and Path(filename).suffix.lower() in {".img", ".bin"}:
                    partition_files.setdefault(Path(filename).stem, row.id)

    if scatter_file_id is None:
        raise ValueError("ZIP contains no scatter file")

    firmware = Firmware(
        name=firmware_name, chipset_id=chipset_id, storage="EMMC",
        tenant_id=tenant_id,
    )
    db.add(firmware)
    db.flush()
    db.add(
        MtkFirmwareDetails(
            firmware_id=firmware.id,
            scatter_file_id=scatter_file_id,
            da_file_id=da_file_id,
            preloader_file_id=preloader_file_id,
        )
    )
    db.add_all(
        FirmwarePartition(
            firmware_id=firmware.id,
            partition_name=partition_name,
            file_id=file_id,
        )
        for partition_name, file_id in partition_files.items()
    )
    db.commit()
    return firmware


async def ingest_unisoc_pac(
    db: Session, upload: UploadFile, chipset_id: int, firmware_name: str,
    tenant_id: int,
) -> Firmware:
    chip = db.query(Chipset).filter(Chipset.id == chipset_id).first()
    if chip is None:
        raise ValueError(f"unknown chipset {chipset_id}")

    with tempfile.TemporaryDirectory(prefix="spd_pac_") as tmp:
        pac_path = os.path.join(tmp, "firmware.pac")
        with open(pac_path, "wb") as output:
            output.write(await upload.read())

        try:
            from unisoc_pac_tools import PacArchive
        except ImportError as exc:
            raise RuntimeError("unisoc_pac_tools is not installed") from exc

        archive = PacArchive(pac_path)
        if hasattr(archive, "validate_crc"):
            archive.validate_crc()

        pac_upload = _UploadWrapper(pac_path, os.path.basename(upload.filename or "firmware.pac"))
        try:
            pac_file_id = ingest_file(
                db, pac_upload, "pac", bucket="firmware", tenant_id=tenant_id
            ).id
        finally:
            pac_upload.file.close()

        fdl1_file_id = None
        fdl2_file_id = None
        partition_files: dict[str, object] = {}
        for index, entry in enumerate(archive.entries):
            filename = os.path.basename(entry.name)
            target = os.path.join(tmp, f"{index}_{filename}.img")
            with open(target, "wb") as output:
                output.write(entry.read())
            kind = _classify_spd_file(filename)
            wrapped = _UploadWrapper(target, filename)
            try:
                row = ingest_file(
                    db, wrapped, kind, bucket="firmware", tenant_id=tenant_id
                )
            finally:
                wrapped.file.close()
            if kind == "fdl1" and fdl1_file_id is None:
                fdl1_file_id = row.id
            elif kind == "fdl2" and fdl2_file_id is None:
                fdl2_file_id = row.id
            elif kind == "image" and Path(filename).suffix.lower() in {".img", ".bin"}:
                partition_files.setdefault(Path(filename).stem, row.id)

    firmware = Firmware(
        name=firmware_name, chipset_id=chipset_id, storage="EMMC",
        tenant_id=tenant_id,
    )
    db.add(firmware)
    db.flush()
    db.add(
        SpdFirmwareDetails(
            firmware_id=firmware.id,
            fdl1_file_id=fdl1_file_id,
            fdl2_file_id=fdl2_file_id,
            pac_file_id=pac_file_id,
        )
    )
    db.add_all(
        FirmwarePartition(
            firmware_id=firmware.id,
            partition_name=partition_name,
            file_id=file_id,
        )
        for partition_name, file_id in partition_files.items()
    )
    db.commit()
    return firmware


def _classify_mtk_file(name: str) -> str:
    low = name.lower()
    if "scatter" in low and low.endswith(".txt"):
        return "scatter"
    if re.search(r"(?:^|[_\-.])da(?:[_\-.]|$)|download.?agent", low) and low.endswith((".bin", ".img")):
        return "da"
    if "preloader" in low:
        return "preloader"
    return "image"


def _classify_spd_file(name: str) -> str:
    low = name.lower()
    if "fdl1" in low:
        return "fdl1"
    if "fdl2" in low:
        return "fdl2"
    if low.endswith(".pac"):
        return "pac"
    return "image"
