from fastapi import APIRouter
from sqlalchemy import func, select

from dependencies import AdminUser, Session
from models import Task, User
from schemas_auth import UserWithTaskCount

router = APIRouter(prefix="/admin", tags=["administration"])


@router.get("/users", response_model=list[UserWithTaskCount])
async def list_users(db: Session, _: AdminUser) -> list[UserWithTaskCount]:
    query = (
        select(User.id, User.nickname, User.email, User.role, func.count(Task.id).label("task_count"))
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
        .order_by(User.id)
    )
    rows = (await db.execute(query)).mappings()
    return [UserWithTaskCount.model_validate(row) for row in rows]
