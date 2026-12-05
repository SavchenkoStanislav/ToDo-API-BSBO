from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    StrictBool,
    StringConstraints,
    field_validator,
)


def normalize_boolean(value: object) -> object:
    if isinstance(value, str):
        normalized = value.casefold()
        if normalized in ("true", "false"):
            return normalized == "true"
    return value


Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=100)]
Description = Annotated[str, StringConstraints(max_length=500)]
BooleanValue = Annotated[StrictBool, BeforeValidator(normalize_boolean)]
Quadrant = Literal["Q1", "Q2", "Q3", "Q4"]


class TaskBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title
    description: Description | None = None
    is_important: BooleanValue
    deadline_at: date | None = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    description: Description | None = None
    is_important: BooleanValue | None = None
    deadline_at: date | None = None
    completed: BooleanValue | None = None

    @field_validator("title", "is_important", "completed")
    @classmethod
    def reject_explicit_null(cls, value: str | bool | None) -> str | bool:
        if value is None:
            raise ValueError("Поле нельзя обновить значением null")
        return value


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    id: int
    user_id: int | None
    quadrant: Quadrant
    is_urgent: bool
    days_until_deadline: int | None
    completed: bool
    created_at: datetime
    completed_at: datetime | None = None


class PendingDeadline(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    description: str | None
    created_at: datetime
    deadline_at: date
    days_until_deadline: int


class TimingStatsResponse(BaseModel):
    completed_on_time: int
    completed_late: int
    on_plan_pending: int
    overtime_pending: int
