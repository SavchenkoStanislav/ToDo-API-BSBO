from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from auth_utils import decode_access_token
from database import get_async_session
from models import Task, User
from models.user import UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v2/auth/login")
Session = Annotated[AsyncSession, Depends(get_async_session)]


def unauthorized() -> HTTPException:
    return HTTPException(401, "Недействительный токен или неверные данные входа", headers={"WWW-Authenticate": "Bearer"})


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: Session) -> User:
    try:
        user_id, token_version = decode_access_token(token)
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized() from None
    if not 0 < user_id <= 2_147_483_647:
        raise unauthorized()
    user = await db.get(User, user_id)
    if user is None or user.token_version != token_version:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(403, "Требуются права администратора")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def visible_tasks(query, user: User):
    if user.role == UserRole.ADMIN:
        return query
    return query.where(Task.user_id == user.id)
