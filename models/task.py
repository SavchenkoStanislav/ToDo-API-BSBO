from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, String, Text, case, false, func
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


def utc_today() -> date:
    return datetime.now(UTC).date()


def quadrant_for(important: bool, urgent: bool) -> str:
    if important:
        return "Q1" if urgent else "Q2"
    return "Q3" if urgent else "Q4"


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("quadrant IN ('Q1', 'Q2', 'Q3', 'Q4')", name="tasks_quadrant_check"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", name="fk_tasks_user_id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(256))
    description: Mapped[str | None] = mapped_column(Text)
    is_important: Mapped[bool] = mapped_column(Boolean, server_default=false())
    stored_urgency: Mapped[bool] = mapped_column("is_urgent", Boolean, server_default=false())
    stored_quadrant: Mapped[str] = mapped_column("quadrant", String(2))
    deadline_at: Mapped[date | None] = mapped_column(Date)
    completed: Mapped[bool] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def days_until_deadline(self) -> int | None:
        if self.deadline_at is None:
            return None
        return (self.deadline_at - utc_today()).days

    @hybrid_property
    def is_urgent(self) -> bool:
        days = self.days_until_deadline
        return self.stored_quadrant in ("Q1", "Q3") if days is None else days <= 3

    @is_urgent.inplace.expression
    @classmethod
    def _urgent_sql(cls):
        return case(
            (cls.deadline_at.is_(None), cls.stored_quadrant.in_(("Q1", "Q3"))),
            else_=cls.deadline_at <= utc_today() + timedelta(days=3),
        )

    @hybrid_property
    def quadrant(self) -> str:
        return quadrant_for(self.is_important, self.is_urgent)

    @quadrant.inplace.expression
    @classmethod
    def _quadrant_sql(cls):
        return case(
            (cls.is_important & cls.is_urgent, "Q1"),
            (cls.is_important, "Q2"),
            (cls.is_urgent, "Q3"),
            else_="Q4",
        )
