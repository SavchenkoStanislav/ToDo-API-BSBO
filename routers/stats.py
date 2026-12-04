from typing import Any

from fastapi import APIRouter

from database import tasks_db

QUADRANTS = ("Q1", "Q2", "Q3", "Q4")
router = APIRouter(prefix="/stats", tags=["stats"])


def summarize_tasks(tasks: list[dict[str, Any]]) -> dict:
    by_quadrant = dict.fromkeys(QUADRANTS, 0)
    by_status = {"completed": 0, "pending": 0}

    for task in tasks:
        by_quadrant[task["quadrant"]] += 1
        status = "completed" if task["completed"] else "pending"
        by_status[status] += 1

    return {
        "total_tasks": len(tasks),
        "by_quadrant": by_quadrant,
        "by_status": by_status,
    }


@router.get("/")
async def get_tasks_stats() -> dict:
    return summarize_tasks(tasks_db)
