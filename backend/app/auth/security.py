import hashlib, hmac, secrets, uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, Header, HTTPException, Security, status
from sqlalchemy import text
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.config import settings
from backend.app.models import User, ApiKey

JWT_SECRET = settings.SECRET_KEY
JWT_ALG = settings.ALGORITHM
ACCESS_TTL = timedelta(minutes=15)
REFRESH_TTL = timedelta(days=7)

bearer_scheme = HTTPBearer(auto_error=False)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.username,
        "username": user.username,
        "role": user.role,
        "iat": now,
        "exp": now + ACCESS_TTL,
        "type": "access",
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


def create_refresh_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "iat": now,
        "exp": now + REFRESH_TTL,
        "type": "refresh",
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


def decode_token(token: str, expected_type: str = "access") -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token")
    if payload.get("type") != expected_type:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong token type")
    return payload


async def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not creds:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing bearer token")
    payload = decode_token(creds.credentials, "access")
    user = db.query(User).filter(User.username == payload["sub"]).first()
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "user inactive")
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN,
                                f"role {user.role} not permitted")
        return user
    return dependency


def require_scope(scope: str):
    """For API-key-authenticated automation."""
    async def dependency(
        api_key: Optional[str] = Security(api_key_header),
        tenant_id: int = Header(..., alias="X-Tenant-ID"),
        db: Session = Depends(get_db),
    ):
        if not api_key:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing API key")
        db.execute(
            text("SELECT set_config('app.tenant_id', :tid, true)"),
            {"tid": str(tenant_id)},
        )
        prefix = api_key[:12]
        row = db.query(ApiKey).filter_by(
            key_prefix=prefix, tenant_id=tenant_id, is_active=True
        ).first()
        if not row:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "unknown API key")
        if row.expires_at and row.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "API key expired")
        if not hmac.compare_digest(
            hashlib.sha256(api_key.encode()).hexdigest(), row.key_hash
        ):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "bad API key")
        if scope not in row.scopes and "*" not in row.scopes:
            raise HTTPException(status.HTTP_403_FORBIDDEN,
                                f"API key lacks scope {scope}")
        return row
    return dependency
