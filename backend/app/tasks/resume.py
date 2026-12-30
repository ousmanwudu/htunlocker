from sqlalchemy.orm import Session
from backend.app.models import (
    FlashOperation, FlashOperationPartition,
    OperationStatus,
)

# Engine capabilities: which engines can resume mid-partition?
# MTK: partition-level only (mtkclient writes whole partitions)
# SPD: partition-level + optional offset if FDL2 crashed mid-write
# QCOM: sector-level via edl --resume / rawprogram offset
RESUME_CAPABILITY = {
    "MTK":  {"granularity": "partition"},
    "SPD":  {"granularity": "partition", "offset_resume": True},
    "QCOM": {"granularity": "sector", "offset_resume": True},
}


def get_next_partition(db: Session, operation_id: int) -> FlashOperationPartition | None:
    return (
        db.query(FlashOperationPartition)
        .filter_by(operation_id=operation_id, status="pending")
        .order_by(FlashOperationPartition.id)
        .first()
    )


def mark_partition_done(db: Session, op_id: int, part: str, bytes_written: int):
    row = db.query(FlashOperationPartition).filter_by(
        operation_id=op_id, partition_name=part
    ).first()
    if row:
        row.status = "done"
        row.bytes_written = bytes_written
        row.finished_at = __import__("datetime").datetime.utcnow()
        db.commit()


def reset_failed_partitions(db: Session, operation_id: int):
    """On resume, re-queue partitions that failed or were interrupted."""
    rows = db.query(FlashOperationPartition).filter(
        FlashOperationPartition.operation_id == operation_id,
        FlashOperationPartition.status.in_(["failed", "pending"]),
    ).all()
    for r in rows:
        r.status = "pending"
    db.commit()
    return len(rows)