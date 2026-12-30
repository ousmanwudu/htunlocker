import logging, json, os, shutil, tempfile
from datetime import datetime
from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.celery_app import celery
from backend.app.config import settings
from backend.app.database import SessionLocal
from backend.app.models import (
    Firmware, FlashOperation, FlashOperationPartition, FlashOperationStep,
    FirmwarePartition, OperationStatus, FlashOperation as Op,
)
from backend.app.services.engine_firmware import stage_engine_firmware
from engines.factory import create_engine
import redis

log = logging.getLogger("worker")
redis_pub = redis.from_url(settings.CELERY_RESULT_BACKEND)


def _publish(op_id: int, payload: dict):
    redis_pub.publish(f"op:{op_id}", json.dumps(payload))


def _set_progress(db: Session, op: Op, pct: int, step: str):
    op.progress_pct = pct
    op.heartbeat_at = datetime.utcnow()
    db.commit()
    _publish(op.id, {"progress": pct, "step": step})


@celery.task(bind=True, name="flash.write")
def flash_write_task(self, operation_id: int, firmware_id: int,
                     partition: str,
                     resume: bool = False, tenant_id: int | None = None):
    db = SessionLocal()
    if tenant_id is None:
        db.close()
        return {"status": "failed", "error": "tenant_id is required"}
    db.execute(
        text("SELECT set_config('app.tenant_id', :tid, false)"),
        {"tid": str(tenant_id)},
    )
    db.commit()
    claimed = db.query(Op).filter_by(
        id=operation_id,
        tenant_id=tenant_id,
        status=OperationStatus.pending,
    ).update(
        {
            "status": OperationStatus.running,
            "celery_task_id": self.request.id,
            "worker_id": self.request.hostname,
        },
        synchronize_session=False,
    )
    db.commit()
    if claimed != 1:
        current = db.query(Op).filter_by(
            id=operation_id, tenant_id=tenant_id
        ).first()
        db.execute(text("RESET app.tenant_id"))
        db.commit()
        db.close()
        return {"status": current.status if current else "failed"}

    op = db.query(Op).filter_by(id=operation_id, tenant_id=tenant_id).first()
    fw = db.query(Firmware).filter_by(
        id=firmware_id, tenant_id=tenant_id
    ).first()
    if op is None or fw is None:
        if op is not None:
            op.status = OperationStatus.failed
            op.error_message = "firmware not found for tenant"
            db.commit()
        db.execute(text("RESET app.tenant_id"))
        db.commit()
        db.close()
        return {"status": "failed", "error": "operation or firmware not found"}

    partition_row = db.query(FlashOperationPartition).filter_by(
        operation_id=operation_id, partition_name=partition
    ).first()
    firmware_partition = None if partition == "__full_pac__" else db.query(
        FirmwarePartition
    ).filter_by(firmware_id=firmware_id, partition_name=partition).first()
    image_file_id = (op.metadata_ or {}).get("file_id")
    if firmware_partition is not None and not image_file_id:
        image_file_id = str(firmware_partition.file_id)
    if partition == "__full_pac__" and not image_file_id:
        image_file_id = str(fw.spd_details.pac_file_id) if fw.spd_details else None
    if (partition != "__full_pac__" and firmware_partition is None) or not image_file_id:
        op.status = OperationStatus.failed
        op.error_message = "registered firmware partition image not found"
        if partition_row:
            partition_row.status = "failed"
            partition_row.last_error = op.error_message
            partition_row.finished_at = datetime.utcnow()
        db.commit()
        db.execute(text("RESET app.tenant_id"))
        db.commit()
        db.close()
        return {"status": "failed", "error": op.error_message}

    if partition_row:
        partition_row.status = "running"
        partition_row.started_at = datetime.utcnow()
        partition_row.last_error = None
    db.commit()

    engine = None
    work_dir = tempfile.mkdtemp(prefix=f"flash-operation-{operation_id}-")
    try:
        engine_row, image_path = stage_engine_firmware(
            db, fw, image_file_id, work_dir)
        engine = create_engine(engine_row)

        if partition == "__full_pac__":
            flash_pac = getattr(engine, "flash_pac", None)
            if not callable(flash_pac):
                raise RuntimeError("The selected engine does not support full PAC flashing.")
            _set_progress(db, op, 20, "flash_pac")
            if not flash_pac(image_path):
                raise RuntimeError("Full PAC flashing failed.")
            image_size = os.path.getsize(image_path)
            op.status = OperationStatus.done
            op.progress_pct = 100
            if partition_row:
                partition_row.status = "done"
                partition_row.bytes_written = image_size
                partition_row.total_bytes = image_size
                partition_row.finished_at = datetime.utcnow()
            _set_progress(db, op, 100, "done")
            db.commit()
            return {"status": "done"}

        _set_progress(db, op, 5, "connect")
        if not engine.connect():
            raise RuntimeError("engine.connect() failed")

        _set_progress(db, op, 20, "list_partitions")
        parts = engine.list_partitions()
        matching = next((part for part in parts if part.name == partition), None)
        if matching is None:
            raise RuntimeError(
                f"Partition {partition} is not present on the connected device.")
        image_size = os.path.getsize(image_path)
        if matching.size > 0 and image_size > matching.size:
            raise RuntimeError(
                f"Image for {partition} exceeds the device partition size.")
        _set_progress(db, op, 35, f"found {len(parts)} partitions")

        _set_progress(db, op, 40, f"write:{partition}")
        ok = engine.write_partition(partition, image_path)
        if not ok:
            raise RuntimeError(f"write_partition({partition}) returned False")

        _set_progress(db, op, 90, "reboot")
        engine.reboot()

        op.status = OperationStatus.done
        op.progress_pct = 100
        if partition_row:
            partition_row.status = "done"
            partition_row.finished_at = datetime.utcnow()
            partition_row.bytes_written = image_size
        _set_progress(db, op, 100, "done")
        db.commit()
        return {"status": "done"}

    except SoftTimeLimitExceeded:
        op.status = OperationStatus.timeout
        op.error_message = "soft time limit exceeded"
        if partition_row:
            partition_row.status = "failed"
            partition_row.last_error = op.error_message
            partition_row.finished_at = datetime.utcnow()
        db.commit()
        _publish(op.id, {"error": op.error_message})
        raise
    except Exception as e:
        log.exception("flash failed")
        op.status = OperationStatus.failed
        op.error_message = str(e)
        if partition_row:
            partition_row.status = "failed"
            partition_row.last_error = op.error_message
            partition_row.finished_at = datetime.utcnow()
        db.commit()
        _publish(op.id, {"error": str(e)})
        return {"status": "failed", "error": str(e)}
    finally:
        if engine:
            try:
                engine.close()
            except Exception:
                pass
        shutil.rmtree(work_dir, ignore_errors=True)
        db.rollback()
        db.execute(text("RESET app.tenant_id"))
        db.commit()
        db.close()
