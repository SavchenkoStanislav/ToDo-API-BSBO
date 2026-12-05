import os
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from models import User

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"


def signing_key() -> str:
    key = os.getenv("SECRET_KEY", "")
    if len(key.encode()) < 32:
        raise RuntimeError("Укажите в .env секрет SECRET_KEY длиной от 32 байт.")
    return key


def create_access_token(user: User) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user.id),
            "version": user.token_version,
            "iat": now,
            "exp": now + timedelta(minutes=30),
        },
        signing_key(),
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> tuple[int, int]:
    claims = jwt.decode(
        token,
        signing_key(),
        algorithms=[ALGORITHM],
        options={"require": ["sub", "exp", "iat", "version"]},
    )
    if type(claims["version"]) is not int:
        raise jwt.InvalidTokenError("Invalid token version")
    return int(claims["sub"]), claims["version"]
