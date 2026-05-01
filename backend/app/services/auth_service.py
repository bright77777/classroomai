"""Authentication service: login, refresh tokens, user lookup."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import Token, UserOut
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)


async def authenticate(db: AsyncSession, email: str, password: str) -> Token | None:
    result = await db.execute(select(User).where(User.email == email.lower()))
    user = result.scalar_one_or_none()
    if not user or not user.is_active or not verify_password(password, user.hashed_password):
        return None

    access = create_access_token(str(user.id), {"role": user.role.value})
    refresh = create_refresh_token(str(user.id))
    return Token(
        access_token=access,
        refresh_token=refresh,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


async def refresh_access_token(db: AsyncSession, refresh_token: str) -> str | None:
    try:
        payload = decode_token(refresh_token)
    except ValueError:
        return None
    if payload.get("type") != "refresh":
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        return None
    return create_access_token(str(user.id), {"role": user.role.value})
