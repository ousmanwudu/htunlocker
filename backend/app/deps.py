from fastapi import Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.auth.security import User, get_current_user
from backend.app.database import get_db


def get_tenant_db(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Session:
    if current_user.tenant_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not assigned to a tenant",
        )
    db.execute(
        text("SELECT set_config('app.tenant_id', :tid, false)"),
        {"tid": str(current_user.tenant_id)},
    )
    db.commit()
    try:
        yield db
    finally:
        db.rollback()
        db.execute(text("RESET app.tenant_id"))
        db.commit()
