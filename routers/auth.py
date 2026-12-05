from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from auth_utils import create_access_token, password_hash
from dependencies import CurrentUser, Session, unauthorized
from models import User
from models.user import UserRole
from schemas_auth import PasswordChange, Token, UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])
DUMMY_HASH = password_hash.hash("dummy-password-for-unknown-accounts")


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(data: UserCreate, db: Session) -> User:
    user = User(
        nickname=data.nickname,
        email=str(data.email).casefold(),
        hashed_password=await run_in_threadpool(password_hash.hash, data.password),
        role=UserRole.USER,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        if getattr(error.orig, "sqlstate", None) == "23505":
            raise HTTPException(409, "Email или никнейм уже используется") from None
        raise
    await db.refresh(user)
    return user


@router.post("/login", response_model=Token)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Session) -> Token:
    if len(form.username) > 100 or len(form.password) > 128:
        raise unauthorized()
    user = await db.scalar(select(User).where(User.email == form.username.strip().casefold()))
    hashed = user.hashed_password if user else DUMMY_HASH
    valid = await run_in_threadpool(password_hash.verify, form.password, hashed)
    if user is None or not valid:
        raise unauthorized()
    return Token(access_token=create_access_token(user))


@router.get("/me", response_model=UserResponse)
async def get_me(user: CurrentUser) -> User:
    return user


@router.patch("/change-password", status_code=204, response_class=Response)
async def change_password(data: PasswordChange, user: CurrentUser, db: Session) -> Response:
    locked = await db.scalar(
        select(User).where(User.id == user.id).with_for_update().execution_options(populate_existing=True)
    )
    if locked is None:
        raise unauthorized()
    if not await run_in_threadpool(password_hash.verify, data.old_password, locked.hashed_password):
        raise HTTPException(400, "Неверный текущий пароль")
    locked.hashed_password = await run_in_threadpool(password_hash.hash, data.new_password)
    locked.token_version += 1
    await db.commit()
    return Response(status_code=204)
