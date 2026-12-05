from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, String, Text, false, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("quadrant IN ('Q1', 'Q2', 'Q3', 'Q4')", name="tasks_quadrant_check"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(256))
    description: Mapped[str | None] = mapped_column(Text)
    is_important: Mapped[bool] = mapped_column(Boolean, server_default=false())
    is_urgent: Mapped[bool] = mapped_column(Boolean, server_default=false())
    quadrant: Mapped[str] = mapped_column(String(2))
    completed: Mapped[bool] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False))
