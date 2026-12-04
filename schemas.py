from datetime import datetime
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
    is_urgent: BooleanValue


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    description: Description | None = None
    is_important: BooleanValue | None = None
    is_urgent: BooleanValue | None = None
    completed: BooleanValue | None = None

    @field_validator("title", "is_important", "is_urgent", "completed")
    @classmethod
    def reject_explicit_null(cls, value: str | bool | None) -> str | bool:
        if value is None:
            raise ValueError("Поле нельзя обновить значением null")
        return value


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    id: int
    quadrant: Quadrant
    completed: bool
    created_at: datetime
    completed_at: datetime | None = None
