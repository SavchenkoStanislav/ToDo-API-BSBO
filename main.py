from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from auth_utils import signing_key
from database import close_db, get_async_session, init_db
from routers import admin, auth, stats, tasks
from scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        signing_key()
        await init_db()
        scheduler = start_scheduler()
        try:
            yield
        finally:
            scheduler.shutdown(wait=False)
    finally:
        await close_db()


app = FastAPI(
    title="ToDo лист API",
    description="API для управления задачами по матрице Эйзенхауэра",
    version="3.0.0",
    contact={"name": "Савченко Станислав"},
    lifespan=lifespan,
)
app.include_router(tasks.router, prefix="/api/v2")
app.include_router(stats.router, prefix="/api/v2")
app.include_router(auth.router, prefix="/api/v2")
app.include_router(admin.router, prefix="/api/v2")


@app.get("/")
async def read_root() -> dict:
    return {
        "message": "Task Manager API — Управление задачами по матрице Эйзенхауэра",
        "version": app.version,
        "database": "PostgreSQL",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", responses={503: {"description": "PostgreSQL недоступен"}})
async def health_check(
    response: Response,
    db: Annotated[AsyncSession, Depends(get_async_session)],
) -> dict:
    try:
        await db.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError, TimeoutError):
        response.status_code = 503
        return {"status": "unhealthy", "database": "disconnected"}

    return {"status": "healthy", "database": "connected"}
