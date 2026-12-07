from pydantic import BaseModel, ConfigDict


class BoardComment(BaseModel):
    """One comment on a card as the board lists it: its id, its body exactly as written, and its author. Any other
    key is dropped."""

    model_config = ConfigDict(extra="ignore")

    id: str
    body: str
    author: str
