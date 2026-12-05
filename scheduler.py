import logging
from datetime import UTC

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import or_, update

from database import session_factory
from models import Task

logger = logging.getLogger("uvicorn.error")


async def update_task_urgency() -> None:
    statement = (
        update(Task)
        .where(
            Task.completed.is_(False),
            Task.deadline_at.is_not(None),
            or_(
                Task.stored_urgency.is_distinct_from(Task.is_urgent),
                Task.stored_quadrant.is_distinct_from(Task.quadrant),
            ),
        )
        .values(stored_urgency=Task.is_urgent, stored_quadrant=Task.quadrant)
        .execution_options(synchronize_session=False)
    )
    async with session_factory().begin() as session:
        result = await session.execute(statement)
    logger.info("Пересчёт срочности завершён. Обновлено задач: %d", result.rowcount)


def start_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=UTC)
    scheduler.add_job(
        update_task_urgency,
        trigger="cron",
        hour=9,
        minute=0,
        id="update_urgency",
    )
    scheduler.start()
    return scheduler
