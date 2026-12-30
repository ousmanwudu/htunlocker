"""Stage registered firmware files for a server-side flash engine task."""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.models import FileObject, Firmware
from backend.app.services.s3_client import get_s3_client


def stage_engine_firmware(
    db: Session,
    firmware: Firmware,
    image_file_id: UUID | str,
    work_dir: str,
) -> tuple[SimpleNamespace, str]:
    """Download engine support files and one partition image into ``work_dir``."""
    root = Path(work_dir)
    root.mkdir(parents=True, exist_ok=True)
    client = get_s3_client()
    staged: dict[str, str] = {}

    def stage(file_id, label: str) -> str | None:
        if not file_id:
            return None
        key = str(file_id)
        if key in staged:
            return staged[key]
        try:
            file_uuid = file_id if isinstance(file_id, UUID) else UUID(key)
        except ValueError as exc:
            raise ValueError(f"Invalid file id for {label}.") from exc
        file_row = db.query(FileObject).filter_by(
            id=file_uuid, tenant_id=firmware.tenant_id
        ).first()
        if file_row is None:
            raise FileNotFoundError(f"Registered firmware file {label} was not found.")
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(file_row.filename).name)
        destination = root / f"{label}_{safe_name or 'firmware.bin'}"
        client.download_file(file_row.bucket, file_row.object_key, str(destination))
        staged[key] = str(destination)
        return str(destination)

    mtk_details = firmware.mtk_details
    spd_details = firmware.spd_details
    qcom_details = firmware.qcom_details

    mtk = SimpleNamespace(
        scatter_path=stage(mtk_details.scatter_file_id, "scatter")
        if mtk_details else None,
        da_path=stage(mtk_details.da_file_id, "da")
        if mtk_details else None,
        preloader_path=stage(mtk_details.preloader_file_id, "preloader")
        if mtk_details else None,
        is_v6=mtk_details.is_v6 if mtk_details else False,
    )
    spd = SimpleNamespace(
        fdl1_path=stage(spd_details.fdl1_file_id, "fdl1")
        if spd_details else None,
        fdl1_addr=spd_details.fdl1_addr if spd_details else None,
        fdl2_path=stage(spd_details.fdl2_file_id, "fdl2")
        if spd_details else None,
        fdl2_addr=spd_details.fdl2_addr if spd_details else None,
        pac_path=stage(spd_details.pac_file_id, "pac")
        if spd_details else None,
    )
    qcom = SimpleNamespace(
        programmer_path=stage(qcom_details.programmer_file_id, "programmer")
        if qcom_details else None,
        rawprogram_xml=stage(qcom_details.rawprogram_file_id, "rawprogram")
        if qcom_details else None,
        patch_xml=stage(qcom_details.patch_file_id, "patch")
        if qcom_details else None,
        storage=qcom_details.storage if qcom_details else None,
    )
    image_path = stage(image_file_id, "partition")
    engine_row = SimpleNamespace(
        chipset=firmware.chipset,
        storage=firmware.storage,
        mtk_details=mtk,
        spd_details=spd,
        qcom_details=qcom,
        scatter_path=mtk.scatter_path,
        da_path=mtk.da_path,
        fdl1_path=spd.fdl1_path,
        fdl1_addr=spd.fdl1_addr,
        fdl2_path=spd.fdl2_path,
        fdl2_addr=spd.fdl2_addr,
        pac_path=spd.pac_path,
        programmer_path=qcom.programmer_path,
        rawprogram_xml=qcom.rawprogram_xml,
        patch_xml=qcom.patch_xml,
        storage_type=qcom.storage or firmware.storage,
    )
    return engine_row, image_path
