from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import Date, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models import Task
from models.task import utc_today
from schemas import PendingDeadline, TimingStatsResponse

router = APIRouter(prefix="/stats", tags=["statistics"])
Session = Annotated[AsyncSession, Depends(get_async_session)]


@router.get("/")
async def get_tasks_stats(db: Session) -> dict:
    quadrant = Task.quadrant.label("active_quadrant")
    rows = await db.execute(
        select(quadrant, Task.completed, func.count()).group_by(quadrant, Task.completed)
    )
    by_quadrant = dict.fromkeys(("Q1", "Q2", "Q3", "Q4"), 0)
    by_status = dict.fromkeys(("completed", "pending"), 0)
    for quadrant, completed, count in rows:
        by_quadrant[quadrant] += count
        by_status["completed" if completed else "pending"] += count
    return {"total_tasks": sum(by_status.values()), "by_quadrant": by_quadrant, "by_status": by_status}


@router.get("/deadlines", response_model=list[PendingDeadline])
async def get_pending_deadlines(db: Session):
    query = (
        select(Task)
        .where(Task.completed.is_(False), Task.deadline_at.is_not(None))
        .order_by(Task.deadline_at, Task.id)
    )
    return (await db.scalars(query)).all()


@router.get("/timing", response_model=TimingStatsResponse)
async def get_deadline_stats(db: Session) -> TimingStatsResponse:
    today = utc_today()
    completed = Task.completed.is_(True)
    pending = Task.completed.is_(False)
    completion_date = cast(func.timezone("UTC", Task.completed_at), Date)

    statement = select(
        func.count().filter(completed, completion_date <= Task.deadline_at).label("completed_on_time"),
        func.count().filter(completed, completion_date > Task.deadline_at).label("completed_late"),
        func.count().filter(pending, Task.deadline_at >= today).label("on_plan_pending"),
        func.count().filter(pending, Task.deadline_at < today).label("overtime_pending"),
    ).select_from(Task)
    counters = (await db.execute(statement)).mappings().one()
    return TimingStatsResponse.model_validate(counters)
