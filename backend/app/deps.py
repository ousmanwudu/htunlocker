from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.auth.tenant import set_tenant_context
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
    set_tenant_context(db, current_user.tenant_id)
    return db
