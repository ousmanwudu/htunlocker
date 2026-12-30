from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.app.database import SessionLocal
from backend.app.models import FlashOperation, OperationStatus
from backend.app.celery_app import celery


@celery.task(name="ops.cleanup_stale")
def cleanup_stale_operations():
    """
    Mark operations whose worker stopped heartbeating as timeout.
    Run every 60s via celery beat.
    """
    db = SessionLocal()
    cutoff = datetime.utcnow() - timedelta(seconds=90)
    stale = db.query(FlashOperation).filter(
        FlashOperation.status == OperationStatus.running,
        FlashOperation.heartbeat_at < cutoff,
    ).all()

    for op in stale:
        op.status = OperationStatus.timeout
        op.error_message = "worker heartbeat lost"
        op.finished_at = datetime.utcnow()

    db.commit()
    db.close()
    return {"marked_timeout": len(stale)}