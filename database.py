import os
from collections.abc import AsyncIterator
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from models import Base

load_dotenv(Path(__file__).with_name(".env"))


@lru_cache
def get_engine() -> AsyncEngine:
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise RuntimeError("DATABASE_URL не задана. Укажите URI Supabase в .env.")

    url = make_url(dsn).set(drivername="postgresql+asyncpg")
    transaction_pooler = bool(
        url.host and url.host.endswith(".pooler.supabase.com") and url.port == 6543
    )
    ssl_mode = url.query.get("sslmode")
    local_database = url.host in {"localhost", "127.0.0.1", "::1"}
    url = url.difference_update_query(["sslmode", "pgbouncer"])
    options = {"poolclass": NullPool} if transaction_pooler else {}
    connect_args = {
        "ssl": False if local_database and ssl_mode == "disable" else "require",
        "timeout": 12,
    }
    if transaction_pooler:
        connect_args.update({
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
            "prepared_statement_name_func": lambda: f"__todo_{uuid4().hex}__",
        })
    return create_async_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args=connect_args,
        **options,
    )


@lru_cache
def session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False, autoflush=False)


async def get_async_session() -> AsyncIterator[AsyncSession]:
    async with session_factory()() as session:
        yield session


async def close_db() -> None:
    if get_engine.cache_info().currsize:
        await get_engine().dispose()
    session_factory.cache_clear()
    get_engine.cache_clear()


async def init_db() -> None:
    async with get_engine().begin() as connection:
        await connection.execute(text("SELECT pg_advisory_xact_lock(131400)"))
        await connection.run_sync(Base.metadata.create_all)
        await connection.execute(text(
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 0"
        ))
        await connection.execute(text(
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS user_id INTEGER"
        ))
        foreign_keys = await connection.run_sync(lambda conn: inspect(conn).get_foreign_keys("tasks"))
        if not any(
            key["constrained_columns"] == ["user_id"] and key["referred_table"] == "users"
            for key in foreign_keys
        ):
            await connection.execute(text(
                "ALTER TABLE tasks ADD CONSTRAINT fk_tasks_user_id "
                "FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE"
            ))
        await connection.execute(text("CREATE INDEX IF NOT EXISTS ix_tasks_user_id ON tasks (user_id)"))
        await connection.execute(text(
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS deadline_at DATE"
        ))
        columns = await connection.run_sync(lambda conn: inspect(conn).get_columns("tasks"))
        legacy_urgency = next((column for column in columns if column["name"] == "is_urgent"), None)
        if legacy_urgency is None:
            await connection.execute(text(
                "ALTER TABLE tasks ADD COLUMN is_urgent BOOLEAN NOT NULL DEFAULT false"
            ))
            await connection.execute(text(
                "UPDATE tasks SET is_urgent = true WHERE quadrant IN ('Q1', 'Q3')"
            ))
        elif not legacy_urgency["nullable"] and legacy_urgency["default"] is None:
            await connection.execute(text(
                "ALTER TABLE tasks ALTER COLUMN is_urgent SET DEFAULT false"
            ))
