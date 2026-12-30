from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.deps import get_current_user, get_tenant_db
from backend.app.models import (
    FlashOperation, FlashOperationPartition, OperationStatus, Firmware,
    Chipset, Device,
)
from backend.app.tasks import flash_write_task
from backend.app.tasks.resume import reset_failed_partitions
from backend.app.celery_app import celery
from backend.app.models.operation import User

router = APIRouter(prefix="/operations")


class FlashWriteBody(BaseModel):
    firmware_id: int
    partition: str
    image_path: str
    device_serial: Optional[str] = None


class LocalReportBody(BaseModel):
    firmware_id: Optional[int] = None
    engine: Optional[str] = None
    mode: Optional[str] = None
    partition: Optional[str] = None
    status: Optional[str] = None
    error_message: Optional[str] = None


@router.post("/flash/write")
def enqueue_flash(
    body: FlashWriteBody,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
    db: Session = Depends(get_tenant_db),
    user: User = Depends(get_current_user),
):
    # 1. Idempotency: return existing operation if key already used
    if idempotency_key:
        existing = db.query(FlashOperation).filter_by(
            idempotency_key=idempotency_key, tenant_id=user.tenant_id
        ).first()
        if existing:
            return {
                "operation_id": existing.id,
                "status": existing.status,
                "idempotent_replay": True,
            }

    fw = db.query(Firmware).filter_by(
        id=body.firmware_id, tenant_id=user.tenant_id
    ).first()
    if not fw:
        raise HTTPException(404, "firmware not found")
    chip = db.query(Chipset).get(fw.chipset_id)
    device = None
    if body.device_serial:
        device = db.query(Device).filter_by(
            serial=body.device_serial, tenant_id=user.tenant_id
        ).first()
        if device is None:
            raise HTTPException(404, "device not found")

    op = FlashOperation(
        tenant_id=user.tenant_id,
        firmware_id=fw.id, engine=chip.family,
        device_id=device.id if device else None,
        mode="write", partition_name=body.partition,
        status=OperationStatus.pending,
        idempotency_key=idempotency_key,
        triggered_by=user.id,
        metadata_={"image_path": body.image_path},
    )
    db.add(op)
    try:
        db.flush()
        db.add(FlashOperationPartition(
            operation_id=op.id,
            partition_name=body.partition,
            status="pending",
        ))
        db.commit()
    except Exception:
        # Unique violation on idempotency_key → concurrent request won
        db.rollback()
        existing = (
            db.query(FlashOperation)
            .filter_by(idempotency_key=idempotency_key, tenant_id=user.tenant_id)
            .first()
        )
        if existing:
            return {
                "operation_id": existing.id,
                "status": existing.status,
                "idempotent_replay": True,
            }
        raise

    db.refresh(op)
    task = flash_write_task.delay(
        op.id, fw.id, body.partition, body.image_path, tenant_id=user.tenant_id
    )
    op.celery_task_id = task.id
    db.commit()
    return {"operation_id": op.id, "task_id": task.id, "status": "pending"}

@router.get("/{op_id}/partitions")
def get_operation_partitions(op_id: int, db: Session = Depends(get_tenant_db),
                             user: User = Depends(get_current_user)):
    op = db.query(FlashOperation).filter_by(
        id=op_id, tenant_id=user.tenant_id
    ).first()
    if not op:
        raise HTTPException(404, "operation not found")
    rows = (
        db.query(FlashOperationPartition)
        .filter_by(operation_id=op_id)
        .order_by(FlashOperationPartition.id)
        .all()
    )
    return [
        {
            "id": row.id,
            "operation_id": row.operation_id,
            "partition_name": row.partition_name,
            "status": row.status,
            "bytes_written": row.bytes_written,
            "total_bytes": row.total_bytes,
            "last_error": row.last_error,
            "started_at": row.started_at,
            "finished_at": row.finished_at,
        }
        for row in rows
    ]

@router.get("/list")
def list_operations(limit: int = 50, db: Session = Depends(get_tenant_db),
                    user: User = Depends(get_current_user)):
    ops = (
        db.query(FlashOperation).filter_by(tenant_id=user.tenant_id)
        .order_by(FlashOperation.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": o.id,
            "firmware_id": o.firmware_id,
            "engine": o.engine,
            "mode": o.mode,
            "partition": o.partition_name,
            "status": o.status,
            "error_message": o.error_message,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in ops
    ]


@router.get("/{op_id}")
def get_operation(op_id: int, db: Session = Depends(get_tenant_db),
                  user: User = Depends(get_current_user)):
    op = db.query(FlashOperation).filter_by(
        id=op_id, tenant_id=user.tenant_id
    ).first()
    if op is None:
        raise HTTPException(404, "operation not found")
    return {
        "id": op.id,
        "firmware_id": op.firmware_id,
        "engine": op.engine,
        "mode": op.mode,
        "partition": op.partition_name,
        "status": op.status,
        "error_message": op.error_message,
        "progress_pct": op.progress_pct,
        "created_at": op.created_at.isoformat() if op.created_at else None,
    }


@router.post("/{op_id}/resume")
def resume_operation(op_id: int, db: Session = Depends(get_tenant_db),
                     user: User = Depends(get_current_user)):
    op = db.query(FlashOperation).filter_by(
        id=op_id, tenant_id=user.tenant_id
    ).first()
    if not op:
        raise HTTPException(404, "operation not found")
    if op.status not in ("failed", "timeout"):
        raise HTTPException(
            400, f"cannot resume operation in state {op.status}")
    image_path = (op.metadata_ or {}).get("image_path")
    if not image_path:
        raise HTTPException(400, "operation has no saved image path to resume")
    op.status = "pending"
    reset_failed_partitions(db, op_id)
    db.commit()
    task = flash_write_task.delay(
        op.id, op.firmware_id, op.partition_name, image_path,
        resume=True, tenant_id=user.tenant_id,
    )
    op.celery_task_id = task.id
    db.commit()
    return {"operation_id": op.id, "status": "pending"}


@router.post("/{op_id}/cancel")
def cancel_operation(op_id: int, db: Session = Depends(get_tenant_db),
                     user: User = Depends(get_current_user)):
    op = db.query(FlashOperation).filter_by(
        id=op_id, tenant_id=user.tenant_id
    ).first()
    if op is None:
        raise HTTPException(404, "operation not found")
    if op.status == OperationStatus.cancelled:
        return {"operation_id": op.id, "status": "cancelled"}
    if op.status != OperationStatus.pending:
        raise HTTPException(
            409,
            "Only queued operations can be cancelled safely; an active partition write must finish.",
        )

    finished_at = datetime.now(timezone.utc)
    task_id = op.celery_task_id
    updated = db.query(FlashOperation).filter_by(
        id=op_id,
        tenant_id=user.tenant_id,
        status=OperationStatus.pending,
    ).update(
        {"status": OperationStatus.cancelled, "finished_at": finished_at},
        synchronize_session=False,
    )
    if updated != 1:
        db.rollback()
        raise HTTPException(409, "operation started before cancellation completed")
    db.query(FlashOperationPartition).filter_by(
        operation_id=op_id, status="pending"
    ).update(
        {"status": "cancelled", "finished_at": finished_at},
        synchronize_session=False,
    )
    db.commit()
    if task_id:
        celery.control.revoke(task_id, terminate=False)
    return {"operation_id": op.id, "status": "cancelled"}


@router.post("/local-report")
def local_report(body: LocalReportBody, db: Session = Depends(get_tenant_db),
                 user: User = Depends(get_current_user)):
    firmware = None
    if body.firmware_id is not None:
        firmware = db.query(Firmware).filter_by(
            id=body.firmware_id, tenant_id=user.tenant_id
        ).first()
        if firmware is None:
            raise HTTPException(404, "firmware not found")
    engine = (body.engine or "").upper()
    if engine not in {"MTK", "SPD", "QCOM"}:
        engine = firmware.chipset.family if firmware and firmware.chipset else "MTK"
    op = FlashOperation(
        tenant_id=user.tenant_id,
        firmware_id=body.firmware_id,
        engine=engine,
        mode=body.mode or "write",
        partition_name=body.partition,
        status=body.status or "done",
        error_message=body.error_message,
    )
    db.add(op)
    db.commit()
    db.refresh(op)
    return {"operation_id": op.id}
