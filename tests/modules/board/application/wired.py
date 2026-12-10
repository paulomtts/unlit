"""The board's controller as `bootstrap/` wires it, over the edge fakes, from a starting state written through the
real stores in the sandbox."""
import hashlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any
from uuid import UUID

from tests.fakes.edges import REPO, fake_edges, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_id_source import FakeIdSource
from tests.modules.board import builders
from unlit.bootstrap.app import App
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.domain.published import Card, Document, ProjectRecord

ROOT = REPO / "home"
"""The sandbox root of `builders.HOME`; a `cwd` at or under it makes HOME the current project."""

AWAY_ROOT = REPO / "away"
"""The sandbox root of `builders.AWAY`; neither root is above the other."""

HOME_RECORD = replace(builders.HOME_RECORD, root_path=str(ROOT))
"""HOME as the registry stores it, rooted at `ROOT`."""

AWAY_RECORD = replace(builders.AWAY_RECORD, root_path=str(AWAY_ROOT))
"""AWAY as the registry stores it, rooted at `AWAY_ROOT`."""

_EMPTY_HASH = hashlib.sha256(b"").hexdigest()


@dataclass(frozen=True)
class Wired:
    """The board's real controller and the app it was wired in, whose `ports` a test may read after the call."""

    board: BoardController
    app: App


def wired(
    *,
    registered: Sequence[ProjectRecord] = (HOME_RECORD, AWAY_RECORD),
    cards: Iterable[tuple[str, Card]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    tags: Iterable[tuple[str, str]] = (),
    now: datetime = builders.NOW,
    ids: tuple[UUID, ...] = (builders.AN_ID,),
    author: str | None = "alice",
) -> Wired:
    """The app over `fake_edges` whose clock reads `now` and whose id source answers `ids`, with `registered` in the
    registry, each `(project_id, card)` of `cards`, each `(project_id, entity_id, kind, title, status)` of `others`
    and each `(entity_id, tag)` of `tags` written through the real stores, in that order.

    An `others` kind other than `"document"` raises `ValueError`; a state the stores refuse raises the store's error."""
    app = wired_app(fake_edges(clock=FakeClock(now), ids=FakeIdSource(*ids)), author=author)
    for record in registered:
        app.ports.projects.repo.register(record)
    for project_id, card in cards:
        app.ports.board.cards.add(project_id, card)
    for project_id, entity_id, kind, title, _status in others:
        if kind != "document":
            raise ValueError(f"wired() cannot write an entity of kind {kind!r}")
        app.ports.board.documents.add(project_id, Document(
            id=entity_id, title=title, source_path=f"{entity_id}.md", stem=entity_id, content_hash=_EMPTY_HASH,
            created_at=builders.OLD, updated_at=builders.OLD,
        ))
    for entity_id, tag in tags:
        app.ports.board.tags.add(entity_id, (tag,))
    return Wired(board=app.board, app=app)


def controller(**given: Any) -> BoardController:
    """The board controller of `wired(**given)`."""
    return wired(**given).board
