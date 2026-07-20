from datetime import timedelta
from typing import Annotated, Any, Literal

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops.api.dependencies import get_app_settings, get_session
from sentinelops.core.config import Settings
from sentinelops.core.time import now_local
from sentinelops.infrastructure.db.database import Database
from sentinelops.infrastructure.db.models import User

Role = Literal["responder", "approver"]
password_hash = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


class AuthenticationError(ValueError):
    pass


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    return password_hash.verify(password, encoded)


def create_access_token(user: User, settings: Settings) -> str:
    if settings.jwt_secret is None:
        raise AuthenticationError("JWT secret is not configured")
    issued_at = now_local()
    expires_at = issued_at + timedelta(minutes=settings.jwt_access_token_minutes)
    claims = {
        "sub": user.id,
        "username": user.username,
        "role": user.role,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")


async def authenticate_user(
    session: AsyncSession,
    username: str,
    password: str,
) -> User | None:
    user = await session.scalar(select(User).where(User.username == username))
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        return None
    return user


async def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> User:
    if not settings.auth_enabled:
        demo = await session.scalar(
            select(User).where(User.username == settings.demo_approver_username)
        )
        if demo is not None:
            return demo
        return User(
            id="development-approver",
            username=settings.demo_approver_username,
            password_hash="",
            role="approver",
            is_active=True,
        )
    if credentials is None or settings.jwt_secret is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required"
        )
    try:
        claims: dict[str, Any] = jwt.decode(
            credentials.credentials,
            settings.jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token"
        ) from exc
    user_id = claims.get("sub")
    user = await session.get(User, user_id) if isinstance(user_id, str) else None
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User is inactive or missing"
        )
    return user


def require_role(role: Role) -> Any:
    async def dependency(user: Annotated[User, Depends(current_user)]) -> User:
        if role == "approver" and user.role != "approver":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Approver role required"
            )
        return user

    return dependency


async def seed_demo_users(database: Database, settings: Settings) -> None:
    pairs = (
        (settings.demo_responder_username, settings.demo_responder_password, "responder"),
        (settings.demo_approver_username, settings.demo_approver_password, "approver"),
    )
    if not any(password is not None for _, password, _ in pairs):
        return
    async with database.session_factory() as session:
        for username, password, role in pairs:
            if password is None:
                continue
            user = await session.scalar(select(User).where(User.username == username))
            if user is None:
                session.add(
                    User(
                        username=username,
                        password_hash=hash_password(password.get_secret_value()),
                        role=role,
                        is_active=True,
                    )
                )
            else:
                user.password_hash = hash_password(password.get_secret_value())
                user.role = role
                user.is_active = True
        await session.commit()
