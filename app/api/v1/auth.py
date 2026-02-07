"""Auth API - signup, login."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.schemas import LoginRequest, SignupRequest, SignupResponse, TokenResponse
from app.repositories.user_repo import UserRepo

router = APIRouter()


@router.post("/signup", response_model=SignupResponse)
async def signup(
    body: SignupRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create a new user. Required before starting quiz."""
    repo = UserRepo(db)
    existing = await repo.get_by_email(body.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    user = await repo.create(body.email, hash_password(body.password))
    return SignupResponse(id=user.id, email=user.email)


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Login and get JWT token."""
    repo = UserRepo(db)
    user = await repo.get_by_email(body.email)
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token({"sub": user.id})
    return TokenResponse(access_token=token)
