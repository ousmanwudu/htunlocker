import logging, json
from datetime import datetime
from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.celery_app import celery
from backend.app.config import settings
from backend.app.database import SessionLocal
from backend.app.models import (
    Firmware, FlashOperation, FlashOperationPartition, FlashOperationStep,
    OperationStatus, FlashOperation as Op,
)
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
                     partition: str, image_path: str,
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
    if partition_row:
        partition_row.status = "running"
        partition_row.started_at = datetime.utcnow()
        partition_row.last_error = None
    db.commit()

    engine = None
    try:
        engine = create_engine(fw)

        _set_progress(db, op, 5, "connect")
        if not engine.connect():
            raise RuntimeError("engine.connect() failed")

        _set_progress(db, op, 20, "list_partitions")
        parts = engine.list_partitions()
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
            try:
                import os
                partition_row.bytes_written = os.path.getsize(image_path)
            except OSError:
                pass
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
        db.rollback()
        db.execute(text("RESET app.tenant_id"))
        db.commit()
        db.close()
