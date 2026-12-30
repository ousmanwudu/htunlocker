from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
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
    tenant_ids = db.execute(text("SELECT id FROM tenants")).scalars().all()
    marked = 0
    try:
        for tenant_id in tenant_ids:
            db.execute(
                text("SELECT set_config('app.tenant_id', :tid, false)"),
                {"tid": str(tenant_id)},
            )
            db.commit()
            stale = db.query(FlashOperation).filter(
                FlashOperation.status == OperationStatus.running,
                FlashOperation.heartbeat_at < cutoff,
            ).all()
            for op in stale:
                op.status = OperationStatus.timeout
                op.error_message = "worker heartbeat lost"
                op.finished_at = datetime.utcnow()
            marked += len(stale)
            db.commit()
    finally:
        db.rollback()
        db.execute(text("RESET app.tenant_id"))
        db.commit()
        db.close()
    return {"marked_timeout": marked}
