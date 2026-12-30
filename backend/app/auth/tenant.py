from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.database import get_db
from backend.app.auth.security import get_current_user, User


def set_tenant_context(db: Session, tenant_id: int) -> None:
    db.execute(
        text("SELECT set_config('app.tenant_id', :tid, true)"),
        {"tid": str(tenant_id)},
    )


def get_tenant_id(
    user: User = Depends(get_current_user),
    x_tenant_id: str | None = Header(None, alias="X-Tenant-ID"),
) -> int:
    if user.tenant_id is None:
        raise HTTPException(401, "user has no tenant")
    # Optional: allow admins to override tenant via header
    if x_tenant_id and user.role == "admin":
        return int(x_tenant_id)
    return user.tenant_id


def get_tenant_db(
    tenant_id: int = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    """
    Set app.tenant_id for the request transaction.
    SET LOCAL scopes the setting to the current transaction only.
    """
    db.execute(text("SET LOCAL app.tenant_id = :tid"), {"tid": tenant_id})
    try:
        yield db
    finally:
        # SET LOCAL resets automatically on commit/rollback, but reset
        # explicitly as a defense-in-depth measure.
        db.execute(text("RESET app.tenant_id"))