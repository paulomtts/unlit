from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    """Shared config of the stored run config records: an unknown key is a validation error, never a silent drop."""

    model_config = ConfigDict(extra="forbid")


class HarnessAssignment(_Model):
    """One entry of a stored `RunConfig.harness_map`: the harness and the model a role gets, each a non-empty string and
    both required."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)


class CheckConfig(BaseModel):
    """The checker of a stored run: the commands that check a subtask's work, how many times the fixer may run for one
    subtask, and the paths, relative to the repository, the fixer may not change.

    `commands` holds at least one command, each a non-empty string, kept in order. `max_fixes` is 1 to 5, 2 when not
    given. `protected` is `[]` when not given. An unknown key or a value out of bounds is a validation error, and so is
    assigning a field. What `model_dump(mode="json")` or `model_dump_json()` gives loads back equal.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    commands: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)
    max_fixes: int = Field(default=2, ge=1, le=5)
    protected: list[str] = Field(default_factory=list)
