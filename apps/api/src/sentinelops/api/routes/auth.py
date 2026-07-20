from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops.api.dependencies import get_app_settings, get_session
from sentinelops.api.schemas import AuthConfigRead, LoginRequest, TokenRead, UserRead
from sentinelops.core.config import Settings
from sentinelops.core.security import authenticate_user, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/config", response_model=AuthConfigRead)
async def auth_config(settings: Settings = Depends(get_app_settings)) -> AuthConfigRead:
    return AuthConfigRead(
        enabled=settings.auth_enabled,
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
    )


@router.post("/token", response_model=TokenRead)
async def issue_token(
    payload: LoginRequest,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> TokenRead:
    user = await authenticate_user(session, payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenRead(
        access_token=create_access_token(user, settings),
        token_type="bearer",
        expires_in=settings.jwt_access_token_minutes * 60,
        user=UserRead.model_validate(user),
    )
