import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.limiter import limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    fake_verify,
    hash_password,
    verify_password,
)
from app.db import get_db
from app.models.user import User
from app.schemas.user import (
    AccessTokenOnly,
    AuthResponse,
    LoginIn,
    RefreshIn,
    RegisterIn,
    UserOut,
)

router = APIRouter()


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterIn, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="email already registered") from None
    await db.refresh(user)

    return AuthResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
        user=UserOut.model_validate(user),
    )


@router.post("/login", response_model=AuthResponse)
@limiter.limit("5/minute")
async def login(
    request: Request, payload: LoginIn, db: AsyncSession = Depends(get_db)
) -> AuthResponse:
    user = await db.scalar(select(User).where(User.email == payload.email))

    if user is None:
        fake_verify()
        raise HTTPException(status_code=401, detail="invalid email or password")
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid email or password")

    return AuthResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
        user=UserOut.model_validate(user),
    )


@router.post("/refresh", response_model=AccessTokenOnly)
async def refresh(payload: RefreshIn) -> AccessTokenOnly:
    try:
        decoded = decode_token(payload.refresh_token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid or expired refresh token") from None

    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="not a refresh token")

    return AccessTokenOnly(access_token=create_access_token(decoded["sub"]))
