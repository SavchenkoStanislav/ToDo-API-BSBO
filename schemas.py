from typing import Annotated

from pydantic import BaseModel, ConfigDict, StrictBool, StringConstraints


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    description: str | None = None
    is_important: StrictBool
    is_urgent: StrictBool
