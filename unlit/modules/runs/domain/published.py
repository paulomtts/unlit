from pydantic import BaseModel, ConfigDict, Field

from unlit.modules.runs.domain.models import (
    Attempt,
    CheckConfig,
    Dispatch,
    HarnessAssignment,
    Launcher,
    PhaseRun,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)
from unlit.modules.runs.domain.settings import IsolationRequest, RecordedSettings

__all__ = [
    "Attempt",
    "Card",
    "CardNode",
    "CheckConfig",
    "Dispatch",
    "HarnessAssignment",
    "IsolationRequest",
    "Launcher",
    "PhaseRun",
    "RecordedSettings",
    "Run",
    "RunConfig",
    "Status",
    "StoryRun",
    "SubtaskRun",
]


class Card(BaseModel):
    """One card as the board's `show` reports it (`unlit show`).

    Unknown keys are ignored, not kept and not dumped. `status` is any non-empty string of the board's vocabulary, not
    the run lifecycle `Status`. `blocked_by` holds the ids this card waits on; `created_at` is the board's ISO string,
    kept as printed.
    """

    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1)
    title: str
    status: str = Field(min_length=1)
    parent_id: str | None = None
    description: str | None = None
    blocked_by: list[str] = Field(default_factory=list)
    created_at: str | None = None


class CardNode(BaseModel):
    """One node of the board's `tree` (`unlit tree`): a card plus its nested descendants.

    A node carries no `parent_id` of its own: the nesting under `children` is what keeps milestone, story and subtask
    depth. Unknown keys are ignored, as for `Card`. `written_at` is when the board last wrote the card, as an ISO
    string, and is left out of a dump.
    """

    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1)
    title: str
    status: str = Field(min_length=1)
    description: str | None = None
    blocked_by: list[str] = Field(default_factory=list)
    created_at: str | None = None
    written_at: str | None = Field(default=None, exclude=True)
    children: list["CardNode"] = Field(default_factory=list)
