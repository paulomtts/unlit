from dataclasses import dataclass

from unlit.modules.board.domain.published import Card, Owner


@dataclass(frozen=True)
class Added:
    card: Card


@dataclass(frozen=True)
class Outside:
    start: str


@dataclass(frozen=True)
class Missing:
    card_id: str


@dataclass(frozen=True)
class Foreign:
    card_id: str
    owner: Owner


AddCardResult = Added | Outside | Missing | Foreign
