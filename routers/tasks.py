import re
from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Response
from snowballstemmer import stemmer

from database import tasks_db
from routers.stats import QUADRANTS
from schemas import TaskCreate, TaskResponse, TaskUpdate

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


def quadrant_for(is_important: bool, is_urgent: bool) -> str:
    if is_important:
        return "Q1" if is_urgent else "Q2"
    return "Q3" if is_urgent else "Q4"


def find_task(task_id: int) -> dict[str, Any]:
    for task in tasks_db:
        if task["id"] == task_id:
            return task
    raise HTTPException(404, "Задача не найдена")


def set_completion(task: dict[str, Any], completed: bool) -> None:
    task["completed"] = completed
    if not completed:
        task["completed_at"] = None
    elif task.get("completed_at") is None:
        task["completed_at"] = datetime.now()


@router.post("/", response_model=TaskResponse, status_code=201)
async def create_task(task: TaskCreate) -> dict:
    created = {
        "id": max((item["id"] for item in tasks_db), default=0) + 1,
        **task.model_dump(),
        "quadrant": quadrant_for(task.is_important, task.is_urgent),
        "completed": False,
        "created_at": datetime.now(),
        "completed_at": None,
    }
    tasks_db.append(created)
    return created


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int) -> dict:
    return find_task(task_id)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate) -> dict:
    task = find_task(task_id)
    fields = task_update.model_dump(exclude_unset=True)
    if "completed" in fields:
        set_completion(task, fields.pop("completed"))
    task.update(fields)
    if "is_important" in fields or "is_urgent" in fields:
        task["quadrant"] = quadrant_for(task["is_important"], task["is_urgent"])
    return task


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int) -> dict:
    task = find_task(task_id)
    set_completion(task, True)
    return task


@router.delete("/{task_id}", status_code=204, response_class=Response)
async def delete_task(task_id: int) -> Response:
    tasks_db.remove(find_task(task_id))
    return Response(status_code=204)
