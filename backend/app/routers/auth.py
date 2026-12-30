from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.deps import get_current_user
from backend.app.models.operation import User
from backend.app.schemas.auth import Token, UserCreate, UserLogin, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_token(data: dict, token_type: str, lifetime: timedelta) -> str:
    to_encode = data.copy()
    to_encode.update({
        "exp": datetime.now(timezone.utc) + lifetime,
        "type": token_type,
    })
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def _token_pair(user: User) -> Token:
    claims = {"sub": user.username, "tenant_id": user.tenant_id, "role": user.role}
    return Token(
        access_token=create_token(
            claims, "access", timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        ),
        refresh_token=create_token(claims, "refresh", timedelta(days=30)),
        user={"id": user.id, "username": user.username, "role": user.role},
    )


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="Username already registered")

    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=pwd_context.hash(payload.password),
        tenant_id=1,
        role="operator",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(
    payload: UserLogin,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        or_(User.username == payload.username, User.email == payload.username)
    ).first()
    if not user or not user.password_hash or not pwd_context.verify(
        payload.password, user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    return _token_pair(user)


@router.post("/refresh", response_model=Token)
def refresh(payload: dict, db: Session = Depends(get_db)):
    token = payload.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="refresh token required")
    try:
        claims = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        if claims.get("type") != "refresh":
            raise JWTError("wrong token type")
    except JWTError:
        raise HTTPException(status_code=401, detail="invalid refresh token")
    user = db.query(User).filter(User.username == claims.get("sub")).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="user inactive")
    return _token_pair(user)


@router.get("/me", response_model=UserRead)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user
# from fastapi import APIRouter, Depends, HTTPException
# from pydantic import BaseModel
# from sqlalchemy.orm import Session
# from backend.app.database import get_db
# from backend.app.models import User
# from backend.app.auth.security import (
#     create_access_token, create_refresh_token, decode_token
# )

# router = APIRouter(prefix="/auth")


# class LoginBody(BaseModel):
#     username: str
#     password: str


# @router.post("/login")
# def login(body: LoginBody, db: Session = Depends(get_db)):
#     user = db.query(User).filter_by(username=body.username).first()
#     if not user or not verify_password(body.password, user.password_hash):
#         raise HTTPException(401, "bad credentials")
#     return {
#         "access_token": create_access_token(user),
#         "refresh_token": create_refresh_token(user),
#         "token_type": "bearer",
#     }


# class RefreshBody(BaseModel):
#     refresh_token: str


# @router.post("/refresh")
# def refresh(body: RefreshBody, db: Session = Depends(get_db)):
#     payload = decode_token(body.refresh_token, "refresh")
#     user = db.query(User).get(int(payload["sub"]))
#     if not user or not user.is_active:
#         raise HTTPException(401, "user inactive")
#     return {
#         "access_token": create_access_token(user),
#         "refresh_token": create_refresh_token(user),
#         "token_type": "bearer",
#     }
