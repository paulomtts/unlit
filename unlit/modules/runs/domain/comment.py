from dataclasses import dataclass


@dataclass(frozen=True)
class Comment:
    """One composed outcome comment: the card it goes on, its idempotency key and its text."""

    card_id: str
    key: str
    body: str
