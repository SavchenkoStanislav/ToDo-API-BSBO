from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import func, literal_column, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import CurrentUser, Session, visible_tasks
from models import Task, User
from models.task import quadrant_for, utc_today
from schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


async def find_task(db: AsyncSession, task_id: int, user: User, *, for_update: bool = False) -> Task:
    query = select(Task).where(Task.id == task_id)
    if for_update:
        query = query.where(Task.user_id == user.id).with_for_update()
    else:
        query = visible_tasks(query, user)
    task = await db.scalar(query)
    if task is None:
        raise HTTPException(404, "Задача не найдена")
    return task


def set_completion(task: Task, completed: bool) -> None:
    task.completed = completed
    if not completed:
        task.completed_at = None
    elif task.completed_at is None:
        task.completed_at = func.now()


@router.get("", response_model=list[TaskResponse])
async def get_tasks(db: Session, user: CurrentUser):
    return (await db.scalars(visible_tasks(select(Task).order_by(Task.id), user))).all()


@router.get("/quadrant/{quadrant}", response_model=list[TaskResponse])
async def get_tasks_by_quadrant(quadrant: str, db: Session, user: CurrentUser):
    if quadrant not in ("Q1", "Q2", "Q3", "Q4"):
        raise HTTPException(400, "Неверный квадрант. Используйте: Q1, Q2, Q3, Q4")
    return (await db.scalars(visible_tasks(select(Task).where(Task.quadrant == quadrant).order_by(Task.id), user))).all()


@router.get("/search", response_model=list[TaskResponse])
async def search_tasks(db: Session, user: CurrentUser, q: Annotated[str, Query(min_length=2)]):
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(422, "Ключевое слово должно содержать минимум 2 символа")
    filters = [Task.title.icontains(query, autoescape=True), Task.description.icontains(query, autoescape=True)]
    if query.isalpha() and all("а" <= char <= "я" or char == "ё" for char in query.casefold()):
        russian = literal_column("'russian'::regconfig")
        document = Task.title + " " + func.coalesce(Task.description, "")
        filters.append(func.to_tsvector(russian, document).op("@@")(func.plainto_tsquery(russian, query)))
    tasks = (await db.scalars(visible_tasks(select(Task).where(or_(*filters)).order_by(Task.id), user))).all()
    if not tasks:
        raise HTTPException(404, "Задачи по запросу не найдены")
    return tasks


@router.get("/status/{status}", response_model=list[TaskResponse])
async def get_tasks_by_status(status: str, db: Session, user: CurrentUser):
    if status not in ("completed", "pending"):
        raise HTTPException(404, "Неизвестный статус. Используйте: completed, pending")
    query = select(Task).where(Task.completed.is_(status == "completed")).order_by(Task.id)
    return (await db.scalars(visible_tasks(query, user))).all()


@router.post("/", response_model=TaskResponse, status_code=201)
async def create_task(data: TaskCreate, db: Session, user: CurrentUser):
    urgent = data.deadline_at is not None and (data.deadline_at - utc_today()).days <= 3
    task = Task(
        **data.model_dump(),
        user_id=user.id,
        stored_urgency=urgent,
        stored_quadrant=quadrant_for(data.is_important, urgent),
        completed=False,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


@router.get("/today", response_model=list[TaskResponse])
async def get_tasks_due_today(db: Session, user: CurrentUser):
    query = select(Task).where(Task.deadline_at == utc_today()).order_by(Task.id)
    return (await db.scalars(visible_tasks(query, user))).all()


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int, db: Session, user: CurrentUser):
    return await find_task(db, task_id, user)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, data: TaskUpdate, db: Session, user: CurrentUser):
    task = await find_task(db, task_id, user, for_update=True)
    fields = data.model_dump(exclude_unset=True)
    if "completed" in fields:
        set_completion(task, fields.pop("completed"))
    for key, value in fields.items():
        setattr(task, key, value)
    if "is_important" in fields or "deadline_at" in fields:
        cleared = "deadline_at" in fields and task.deadline_at is None
        task.stored_urgency = not cleared and task.is_urgent
        task.stored_quadrant = quadrant_for(task.is_important, task.stored_urgency)
    await db.commit()
    await db.refresh(task)
    return task


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int, db: Session, user: CurrentUser):
    task = await find_task(db, task_id, user, for_update=True)
    set_completion(task, True)
    await db.commit()
    await db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204, response_class=Response)
async def delete_task(task_id: int, db: Session, user: CurrentUser) -> Response:
    task = await find_task(db, task_id, user, for_update=True)
    await db.delete(task)
    await db.commit()
    return Response(status_code=204)
