from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models import Task

router = APIRouter(prefix="/stats", tags=["statistics"])
Session = Annotated[AsyncSession, Depends(get_async_session)]


@router.get("/")
async def get_tasks_stats(db: Session) -> dict:
    rows = await db.execute(
        select(Task.quadrant, Task.completed, func.count()).group_by(Task.quadrant, Task.completed)
    )
    by_quadrant = dict.fromkeys(("Q1", "Q2", "Q3", "Q4"), 0)
    by_status = dict.fromkeys(("completed", "pending"), 0)
    for quadrant, completed, count in rows:
        by_quadrant[quadrant] += count
        by_status["completed" if completed else "pending"] += count
    return {"total_tasks": sum(by_status.values()), "by_quadrant": by_quadrant, "by_status": by_status}
