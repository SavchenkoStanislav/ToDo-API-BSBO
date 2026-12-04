import re
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query
from snowballstemmer import stemmer

from database import tasks_db
from routers.stats import QUADRANTS
from schemas import TaskCreate

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.get("")
async def get_all_tasks() -> dict:
    return {"count": len(tasks_db), "tasks": tasks_db}


@router.get("/quadrant/{quadrant}")
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in QUADRANTS:
        raise HTTPException(400, "Неверный квадрант. Используйте: Q1, Q2, Q3, Q4")

    tasks = [task for task in tasks_db if task["quadrant"] == quadrant]
    return {"quadrant": quadrant, "count": len(tasks), "tasks": tasks}


@router.get("/status/{status}")
async def get_tasks_by_status(status: str) -> dict:
    if status not in ("completed", "pending"):
        raise HTTPException(404, "Неизвестный статус. Используйте: completed, pending")

    completed = status == "completed"
    tasks = [task for task in tasks_db if task["completed"] == completed]
    return {"status": status, "count": len(tasks), "tasks": tasks}


@router.get("/search")
async def search_tasks(q: str = Query(min_length=2)) -> dict:
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(422, "Ключевое слово должно содержать минимум 2 символа")

    needle = query.casefold()
    russian_stemmer = stemmer("russian")
    russian_word = re.compile(r"[а-яё]+")
    query_stem = (
        russian_stemmer.stemWord(needle) if russian_word.fullmatch(needle) else None
    )

    tasks = []
    for task in tasks_db:
        text = f'{task["title"]}\n{task["description"] or ""}'.casefold()
        if needle in text:
            tasks.append(task)
        elif query_stem is not None:
            words = russian_word.findall(text)
            if query_stem in russian_stemmer.stemWords(words):
                tasks.append(task)
    if not tasks:
        raise HTTPException(404, "Задачи по запросу не найдены")

    return {"query": query, "count": len(tasks), "tasks": tasks}


@router.post("", status_code=201)
async def create_task(task: TaskCreate) -> dict:
    quadrants = {
        (True, True): "Q1",
        (True, False): "Q2",
        (False, True): "Q3",
        (False, False): "Q4",
    }
    created = {
        "id": max((item["id"] for item in tasks_db), default=0) + 1,
        **task.model_dump(),
        "quadrant": quadrants[task.is_important, task.is_urgent],
        "completed": False,
        "created_at": datetime.now(),
    }
    tasks_db.append(created)
    return {"message": "Запись успешно создана!", "task": created}


@router.get("/{task_id}")
async def get_task_by_id(task_id: int) -> dict:
    for task in tasks_db:
        if task["id"] == task_id:
            return task
    raise HTTPException(404, "Задача не найдена")
