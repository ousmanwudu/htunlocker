import logging, json
from datetime import datetime
from celery.exceptions import SoftTimeLimitExceeded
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
                     resume: bool = False):
    db = SessionLocal()
    op = db.query(Op).get(operation_id)
    fw = db.query(Firmware).get(firmware_id)

    if not op or not fw:
        db.close()
        return {"status": "failed", "error": "operation or firmware not found"}

    op.celery_task_id = self.request.id
    op.worker_id = self.request.hostname
    op.status = OperationStatus.running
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
        db.close()
