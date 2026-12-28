"""The board's records as the workflow reads them: a card, a node of the card tree, a comment."""

from pydantic import BaseModel, ConfigDict, Field


class Card(BaseModel):
    """One card as the board answers `show` and `set_status`.

    Unknown keys are ignored. `id` and `status` are never empty; `status` is any string of the board's vocabulary, and
    `blocked` is one the board derives, never stores. `parent_id` is `None` for a top-level card. `blocked_by` holds the
    ids the card waits on; `created_at` is the board's ISO timestamp, kept as given.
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
    """One node of the card tree the board answers to `tree` and `roots`: a card and its descendants, nested.

    A node carries no `parent_id`: its place under `children` is its depth. Unknown keys, `parent_id` among them, are
    ignored; every child is validated as a node. `written_at` is when the card was last written, as an ISO string,
    and is left out of a dump.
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


class BoardComment(BaseModel):
    """One comment on a card as the board lists it: its id, its body exactly as written, and its author. Any other key
    is dropped."""

    model_config = ConfigDict(extra="ignore")

    id: str
    body: str
    author: str
