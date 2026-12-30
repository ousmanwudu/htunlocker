from sqlalchemy import text
from sqlalchemy.orm import Session


def acquire_device_lock(db: Session, device_key: str) -> bool:
    """
    Try to acquire an exclusive advisory lock for a device serial.
    Returns False if another session already holds it.
    """
    # pg_try_advisory_lock returns true if lock acquired
    result = db.execute(
        text("SELECT pg_try_advisory_lock(hashtext(:key))"),
        {"key": device_key},
    ).scalar()
    return bool(result)


def release_device_lock(db: Session, device_key: str):
    db.execute(
        text("SELECT pg_advisory_unlock(hashtext(:key))"),
        {"key": device_key},
    )