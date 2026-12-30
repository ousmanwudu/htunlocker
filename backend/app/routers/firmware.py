from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional
from backend.app.deps import get_tenant_db
from backend.app.models import (
    AvbVerification, Firmware, FirmwarePartition, FirmwareVerification,
    MtkFirmwareDetails, SpdFirmwareDetails,
    QcomFirmwareDetails, Chipset, FileObject,
)
from backend.app.schemas.firmware import StorageType, ExploitType
from backend.app.services.package_ingest import (
    ingest_mtk_zip, ingest_unisoc_pac
)
from backend.app.auth.security import require_roles
from backend.app.models.operation import User
from backend.app.services.s3_client import generate_presigned_url

router = APIRouter(prefix="/firmwares")


def _file_url(db: Session, file_id):
    if not file_id:
        return None
    row = db.get(FileObject, file_id)
    if row is None:
        return None
    return generate_presigned_url(row.object_key, row.bucket)


@router.get("")
def list_firmwares(
    db: Session = Depends(get_tenant_db),
    user: User = Depends(require_roles("admin", "operator", "superadmin")),
):
    rows = db.query(Firmware).filter_by(tenant_id=user.tenant_id).order_by(Firmware.id.desc()).all()
    return [
        {
            "id": fw.id,
            "name": fw.name,
            "chipset": fw.chipset.name if fw.chipset else "",
            "storage": fw.storage,
            "android_version": fw.android_version,
        }
        for fw in rows
    ]


@router.get("/{firmware_id}")
def get_firmware(
    firmware_id: int,
    db: Session = Depends(get_tenant_db),
    user: User = Depends(require_roles("admin", "operator", "superadmin")),
):
    fw = db.query(Firmware).filter_by(
        id=firmware_id, tenant_id=user.tenant_id
    ).first()
    if fw is None:
        raise HTTPException(404, "firmware not found")

    result = {
        "id": fw.id,
        "name": fw.name,
        "chipset": fw.chipset.name if fw.chipset else "",
        "storage": fw.storage,
        "mtk_details": None,
        "spd_details": None,
        "qcom_details": None,
        "partitions": [
            {
                "name": part.partition_name,
                "file_id": str(part.file_id),
                "url": _file_url(db, part.file_id),
            }
            for part in fw.partitions
        ],
    }
    if fw.mtk_details:
        detail = fw.mtk_details
        result["mtk_details"] = {
            "scatter_file_id": str(detail.scatter_file_id),
            "scatter_url": _file_url(db, detail.scatter_file_id),
            "da_file_id": str(detail.da_file_id) if detail.da_file_id else None,
            "da_url": _file_url(db, detail.da_file_id),
            "preloader_file_id": str(detail.preloader_file_id) if detail.preloader_file_id else None,
            "preloader_url": _file_url(db, detail.preloader_file_id),
            "is_v6": detail.is_v6,
        }
    if fw.spd_details:
        detail = fw.spd_details
        result["spd_details"] = {
            "fdl1_file_id": str(detail.fdl1_file_id) if detail.fdl1_file_id else None,
            "fdl1_url": _file_url(db, detail.fdl1_file_id),
            "fdl1_addr": detail.fdl1_addr,
            "fdl2_file_id": str(detail.fdl2_file_id) if detail.fdl2_file_id else None,
            "fdl2_url": _file_url(db, detail.fdl2_file_id),
            "fdl2_addr": detail.fdl2_addr,
            "pac_file_id": str(detail.pac_file_id) if detail.pac_file_id else None,
            "pac_url": _file_url(db, detail.pac_file_id),
        }
    if fw.qcom_details:
        detail = fw.qcom_details
        result["qcom_details"] = {
            "programmer_file_id": str(detail.programmer_file_id),
            "programmer_url": _file_url(db, detail.programmer_file_id),
            "rawprogram_file_id": str(detail.rawprogram_file_id) if detail.rawprogram_file_id else None,
            "rawprogram_url": _file_url(db, detail.rawprogram_file_id),
            "patch_file_id": str(detail.patch_file_id) if detail.patch_file_id else None,
            "patch_url": _file_url(db, detail.patch_file_id),
            "storage": detail.storage,
        }
    return result


@router.get("/{firmware_id}/verifications")
def get_firmware_verifications(
    firmware_id: int,
    db: Session = Depends(get_tenant_db),
    user: User = Depends(require_roles("admin", "operator", "superadmin")),
):
    firmware = db.query(Firmware).filter_by(
        id=firmware_id, tenant_id=user.tenant_id
    ).first()
    if firmware is None:
        raise HTTPException(404, "firmware not found")
    rows = db.query(FirmwareVerification).filter_by(
        firmware_id=firmware_id
    ).order_by(FirmwareVerification.verified_at.desc()).all()
    return [
        {
            "id": row.id,
            "check_type": row.check_type,
            "passed": row.passed,
            "detail": row.detail,
            "verified_at": row.verified_at,
        }
        for row in rows
    ]


@router.get("/{firmware_id}/avb-verifications")
def get_firmware_avb_verifications(
    firmware_id: int,
    db: Session = Depends(get_tenant_db),
    user: User = Depends(require_roles("admin", "operator", "superadmin")),
):
    firmware = db.query(Firmware).filter_by(
        id=firmware_id, tenant_id=user.tenant_id
    ).first()
    if firmware is None:
        raise HTTPException(404, "firmware not found")
    rows = db.query(AvbVerification).filter_by(
        firmware_id=firmware_id
    ).order_by(AvbVerification.verified_at.desc()).all()
    return [
        {
            "id": row.id,
            "passed": row.passed,
            "verified_against": row.verified_against,
            "key_fingerprint": row.key_fingerprint,
            "detail": row.detail,
            "verified_at": row.verified_at,
        }
        for row in rows
    ]


class MtkDetail(BaseModel):
    scatter_file_id: str
    da_file_id: Optional[str] = None
    preloader_file_id: Optional[str] = None
    is_v6: bool = False
    exploit: ExploitType = "none"
    da_is_stock: bool = False


class SpdDetail(BaseModel):
    fdl1_file_id: Optional[str] = None
    fdl1_addr: Optional[int] = None
    fdl2_file_id: Optional[str] = None
    fdl2_addr: Optional[int] = None
    pac_file_id: Optional[str] = None


class QcomDetail(BaseModel):
    programmer_file_id: str
    rawprogram_file_id: Optional[str] = None
    patch_file_id: Optional[str] = None
    storage: StorageType = "UFS"
    pkhash: Optional[str] = None


class FirmwareCreate(BaseModel):
    name: str
    chipset: str
    android_version: Optional[str] = None
    build_number: Optional[str] = None
    storage: StorageType = "UNKNOWN"
    mtk: Optional[MtkDetail] = None
    spd: Optional[SpdDetail] = None
    qcom: Optional[QcomDetail] = None


@router.post("/register")
def register_firmware(
    body: FirmwareCreate,
    db: Session = Depends(get_tenant_db),
    user: User = Depends(require_roles("admin", "operator", "superadmin")),
):
    chip = db.query(Chipset).filter_by(name=body.chipset).first()
    if not chip:
        raise HTTPException(400, f"unknown chipset {body.chipset}")

    fw = Firmware(
        name=body.name, chipset_id=chip.id,
        tenant_id=user.tenant_id,
        android_version=body.android_version,
        build_number=body.build_number, storage=body.storage,
    )
    db.add(fw); db.flush()

    if chip.family == "MTK":
        if not body.mtk:
            raise HTTPException(400, "mtk detail required for MTK chipset")
        db.add(MtkFirmwareDetails(
            firmware_id=fw.id, scatter_file_id=body.mtk.scatter_file_id,
            da_file_id=body.mtk.da_file_id,
            preloader_file_id=body.mtk.preloader_file_id,
            is_v6=body.mtk.is_v6, exploit=body.mtk.exploit,
            da_is_stock=body.mtk.da_is_stock,
        ))
    elif chip.family == "SPD":
        if not body.spd:
            raise HTTPException(400, "spd detail required")
        db.add(SpdFirmwareDetails(
            firmware_id=fw.id, fdl1_file_id=body.spd.fdl1_file_id,
            fdl1_addr=body.spd.fdl1_addr,
            fdl2_file_id=body.spd.fdl2_file_id,
            fdl2_addr=body.spd.fdl2_addr,
            pac_file_id=body.spd.pac_file_id,
        ))
    elif chip.family == "QCOM":
        if not body.qcom:
            raise HTTPException(400, "qcom detail required")
        db.add(QcomFirmwareDetails(
            firmware_id=fw.id,
            programmer_file_id=body.qcom.programmer_file_id,
            rawprogram_file_id=body.qcom.rawprogram_file_id,
            patch_file_id=body.qcom.patch_file_id,
            storage=body.qcom.storage, pkhash=body.qcom.pkhash,
        ))

    db.commit(); db.refresh(fw)
    return {"id": fw.id, "name": fw.name, "chipset": chip.name}


@router.post("/ingest-package")
async def ingest_package(
    package: UploadFile = File(...),
    chipset_id: int = Form(...),
    name: str = Form(...),
    package_type: str = Form(...),          # mtk_zip | unisoc_pac
    android_version: Optional[str] = Form(None),
    db: Session = Depends(get_tenant_db),
    user: User = Depends(require_roles("admin", "operator", "superadmin")),
):
    if package_type == "mtk_zip":
        fw = await ingest_mtk_zip(db, package, chipset_id, name, user.tenant_id)
    elif package_type == "unisoc_pac":
        fw = await ingest_unisoc_pac(db, package, chipset_id, name, user.tenant_id)
    else:
        raise HTTPException(400, f"unknown package_type {package_type}")
    if android_version:
        fw.android_version = android_version
        db.commit()
    return {"firmware_id": fw.id, "name": fw.name}
