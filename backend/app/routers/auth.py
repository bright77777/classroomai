"""Authentication router: /login, /refresh, /me."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.user import Token, TokenRefresh, UserLogin, UserOut
from app.services import auth_service
from app.utils.rbac import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)) -> Token:
    token = await auth_service.authenticate(db, payload.email, payload.password)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants invalides",
        )
    return token


@router.post("/refresh")
async def refresh(payload: TokenRefresh, db: AsyncSession = Depends(get_db)) -> dict:
    new_access = await auth_service.refresh_access_token(db, payload.refresh_token)
    if not new_access:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Jeton de rafraîchissement invalide",
        )
    return {"access_token": new_access, "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
async def me(current: User = Depends(get_current_user)) -> User:
    return current
